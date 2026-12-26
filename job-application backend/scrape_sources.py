"""Public-source aggregation. All imported records require editorial review."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, time as day_time, timedelta, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
import os
from pathlib import Path
import re
import time
import unicodedata
from urllib.parse import urljoin, urlparse, urlunparse, parse_qsl, urlencode
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import psycopg
from psycopg.types.json import Jsonb
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from scrape_work import SCHEMA, EAT, USER_AGENT, MAX_BYTES, parse_posting as parse_work_posting

SOURCES = {
    "ajiracotz": ("https://ajira.co.tz/nafasi-za-kazi-mpya/", "ajiracotz"),
    "work.tz": ("https://work.tz/en/jobs/", "work"),
    "mabumbe": ("https://mabumbe.com/jobs/", "schema"),
    "ajiraleo": ("https://ajiraleo.co.tz/category/jobs/", "leo"),
    "jobweb": ("https://www.jobwebtanzania.com/", "schema"),
    "cvpeople": ("https://www.cvpeopleafrica.com/api/v1/countries/tanzania/jobs", "cv"),
    "ajiramarket": ("https://www.ajiramarket.co.tz/vacancies", "market"),
    "zoom": ("https://www.zoomtanzania.net/jobs/", "schema"),
    "ajiraportal": ("https://portal.ajira.go.tz/candidates/graphql", "portal"),
    "tanzajob": ("https://www.tanzajob.com/", "schema"),
    "greattanzania": ("https://www.greattanzaniajobs.com/search-your-job/newest-jobs", "microdata"),
    "ekazi": ("https://backend.ekazi.co.tz/api/jobs?page=1&limit=100", "ekazi"),
    "kaziconnect": ("https://api.kaziconnect.co.tz/fetch-jobs", "kazi"),
    "makeyourmove": ("https://www.makeyourmove.co.tz/jobs", "move"),
    "jobstanzania": ("https://jobstanzania.co.tz/jobs", "schema"),
}
ALIAS_SCHEMA = """
CREATE TABLE IF NOT EXISTS posting_dedup_keys (
    key text PRIMARY KEY,
    posting_id bigint NOT NULL REFERENCES source_postings(id)
);
CREATE TABLE IF NOT EXISTS posting_source_observations (
    source_url text PRIMARY KEY,
    posting_id bigint NOT NULL REFERENCES source_postings(id),
    source text NOT NULL,
    observed_at timestamptz NOT NULL DEFAULT now(),
    fields jsonb NOT NULL
);
"""


def clean(value):
    return BeautifulSoup(str(value or ""), "html.parser").get_text(" ", strip=True)


def deadline(value):
    value = clean(value).strip()
    if not value:
        return None
    # ISO timestamps preserve the timezone actually published by the source.
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            result = datetime.combine(result.date(), day_time(23, 59, 59))
        return result.replace(tzinfo=EAT) if result.tzinfo is None else result
    except ValueError:
        pass
    value = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", value, flags=re.I)
    value = re.sub(r"^(\d{1,2} [A-Za-z]+), (\d{4})$", r"\1 \2", value)
    for fmt in ("%d %B %Y", "%d %b %Y", "%b %d, %Y", "%B %d, %Y", "%A, %B %d %Y", "%d/%m/%Y"):
        try:
            parsed = datetime.strptime(value, fmt)
            return datetime.combine(parsed.date(), day_time(23, 59, 59), EAT)
        except ValueError:
            continue
    return None


def explicit_deadline(text):
    pattern = r"(?:application\s+deadline|closing\s+date|deadline(?:\s+of\s+this\s+job|\s+for\s+(?:the\s+)?applications?(?:\s+is)?)?|apply\s+before)\s*[:\-]?\s*((?:[A-Za-z]+,?\s+)?\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+,?\s+\d{4}|[A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})"
    dates = [deadline(m) for m in re.findall(pattern, text, re.I)]
    dates = [d for d in dates if d]
    # Conflicting dates require review rather than selecting an arbitrary future date.
    return dates[0] if dates and len({d.date() for d in dates}) == 1 else None


def canonical_url(url):
    p = urlparse(url)
    query = [(k, v) for k, v in parse_qsl(p.query) if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid", "ref"}]
    return urlunparse((p.scheme.lower(), p.netloc.lower().removeprefix("www."), p.path.rstrip("/"), "", urlencode(sorted(query)), p.fragment))


def normalize(text):
    text = unicodedata.normalize("NFKC", str(text or "")).casefold()
    return " ".join(re.findall(r"\w+", text))


def requisition_key(url):
    """Identify a Workday, Oracle or Cornerstone job by employer and job number, however a board formats its link."""
    page = urlparse(url or "")
    host = page.netloc.lower()
    if page.scheme == "https" and host == "jobs.bayer.com":
        job = re.search(r"/job/(JR\d+)(?:/|$)", page.path, re.I)
        return f"workday:bayer|{job[1].upper()}" if job else None
    if page.scheme == "https" and host.endswith(".oraclecloud.com"):
        job = re.search(r"/sites/[^/]+/(?:job|(?:jobs|requisitions)/preview)/(\d+)(?:/|$)", page.path)
        return f"oracle:{host.split('.')[0]}|{job[1]}" if job else None
    if page.scheme == "https" and host.endswith(".csod.com"):
        job = re.search(r"/requisition/(\d+)(?:/|$)", page.path)
        return f"cornerstone:{host.split('.')[0]}|{job[1]}" if job else None
    number = re.search(r"/job/.*_([A-Za-z]*-?\d+(?:-\d+)?)(?:/|$)", page.path)
    if page.scheme != "https" or not host.endswith(".myworkdayjobs.com") or not number:
        return None
    return f"workday:{host.split('.')[0]}|{number[1].upper()}"


def identity_keys(posting):
    title = re.sub(r"\s+(?:at|jobs?\s+at)\s+.*$", "", posting["title"], flags=re.I)
    title = re.sub(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+20\d{2}\b", "", title, flags=re.I)
    title = normalize(title)
    employer = normalize(re.split(r"\s+[–—]\s+", posting.get("employer") or "")[0])
    employer = re.sub(r"\b(?:limited|ltd|plc|llc|corporation)\b", "", employer)
    employer = re.sub(r"\s+tanzania$", "", employer).strip()
    employer = " ".join(employer.split())
    keys = ["source:" + canonical_url(posting["source_url"])]
    apply = posting.get("application_url") or ""
    if urlparse(apply).scheme in {"http", "https"} and len(urlparse(apply).path.strip("/")) > 15:
        keys.append("apply:" + canonical_url(apply) + "|" + title)
        if re.search(r"/(?:job|jobs|vacancies|vacancy)/[^/]+", urlparse(apply).path, re.I):
            keys.append("source:" + canonical_url(apply))
    if re.fullmatch(r"job-\d+", urlparse(apply).fragment, re.I):
        keys.append("apply:" + canonical_url(apply) + "|" + title)
    if requisition := requisition_key(apply):
        keys.append(requisition)
    if employer and not any(w in employer for w in ["undisclosed", "not disclosed", "not stated"]):
        key = [title, employer, normalize(posting.get("location")), posting["deadline_at"].date().isoformat()]
        keys.append("fields:" + "|".join(key))
    return [hashlib.sha256(k.encode()).hexdigest() for k in keys]


class RobotsUnavailable(ValueError):
    """The host could not supply its crawl policy after a retry."""


def access_failure(error):
    """Return the site cooldown or manual review reason for an access response."""
    if isinstance(error, RobotsUnavailable):
        retry_at = datetime.now(timezone.utc) + timedelta(hours=1)
        return {"retry_at": retry_at.isoformat(), "reason": "robots.txt unavailable"}
    if isinstance(error, ValueError) and "access challenge" in str(error):
        return {"review_required": True, "reason": "Access challenge"}
    if not isinstance(error, requests.HTTPError) or error.response is None:
        return None
    response = error.response
    status = response.status_code
    if status in {401, 403}:
        return {"review_required": True, "reason": f"HTTP {status}"}
    header = response.headers.get("Retry-After")
    if status != 429 and not (status in {500, 502, 503, 504} and header):
        return None
    now = datetime.now(timezone.utc)
    retry_at = now + timedelta(hours=1)
    if header:
        try:
            if re.fullmatch(r"[0-9]+", header.strip()):
                retry_at = now + timedelta(seconds=int(header))
            else:
                retry_at = parsedate_to_datetime(header)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
            retry_at = max(retry_at, now + timedelta(minutes=1))
        except OverflowError:
            return {"review_required": True, "reason": f"HTTP {status}: Retry-After exceeds supported range"}
        except (ValueError, TypeError):
            retry_at = now + timedelta(hours=1)
    return {"retry_at": retry_at.isoformat(), "reason": f"HTTP {status}"}


class Client:
    def __init__(self, url, minimum_delay=2):
        self.host = urlparse(url).netloc
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.session.mount("https://", HTTPAdapter(max_retries=Retry(total=0)))
        self.last_request = 0
        self.delay = max(2, minimum_delay)
        self.robots = RobotFileParser()
        try:
            response = self.fetch_robots(urljoin(url, "/robots.txt"))
            if response.status_code == 404:
                self.robots.parse(["User-agent: *", "Allow: /"])
            else:
                response.raise_for_status()
                if "Just a moment" in response.text[:3000]:
                    raise ValueError("Source returned an access challenge")
                if "<html" in response.text[:3000].lower() or "<!doctype html" in response.text[:3000].lower():
                    raise ValueError("Source returned HTML instead of robots.txt")
                self.robots.parse(response.text.splitlines())
            self.delay = max(self.delay, self.robots.crawl_delay(USER_AGENT) or 0)
        except Exception:
            self.session.close()
            raise

    def fetch_robots(self, url):
        for attempt in range(2):
            try:
                response = self.raw(url, robots_request=True)
                # Leave explicit access denials and Retry-After responses to the scheduler.
                if response.status_code in {500, 502, 503, 504} and not response.headers.get("Retry-After"):
                    response.raise_for_status()
                return response
            except requests.exceptions.SSLError:
                raise
            except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as error:
                if attempt == 1:
                    raise RobotsUnavailable(f"robots.txt unavailable after retry: {error}") from error
                time.sleep(max(10, self.delay))

    def raw(self, url, robots_request=False, *, method="GET", payload=None):
        for _ in range(5):
            p = urlparse(url)
            if p.scheme != "https" or p.netloc != self.host:
                raise ValueError("Off-source redirect; needs a separately inspected adapter")
            if not robots_request and not self.robots.can_fetch(USER_AGENT, url):
                raise ValueError("Source robots policy disallows this URL")
            time.sleep(max(0, self.delay - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            response = self.session.request(method, url, json=payload, timeout=(10, 30), allow_redirects=False, stream=True)
            if response.is_redirect and method == "GET":
                url = urljoin(url, response.headers["Location"])
                response.close()
                continue
            body = bytearray()
            for chunk in response.iter_content(65536):
                body.extend(chunk)
                if len(body) > MAX_BYTES:
                    response.close()
                    raise ValueError("Response exceeds 3 MB")
            response.close()
            response._content = bytes(body)
            response.encoding = "utf-8"
            return response
        raise ValueError("Too many redirects")

    def get(self, url):
        for attempt in range(3):
            try:
                response = self.raw(url)
                break
            except (requests.ConnectionError, requests.Timeout):
                if attempt == 2 or self.host == "mabumbe.com":
                    raise
                time.sleep(self.delay * (attempt + 1))
        if "Just a moment" in response.text[:3000]:
            raise ValueError("Source returned an access challenge")
        response.raise_for_status()
        return response


def json_nodes(value):
    if isinstance(value, list):
        for item in value:
            yield from json_nodes(item)
    elif isinstance(value, dict):
        yield value
        if "@graph" in value:
            yield from json_nodes(value["@graph"])


def application_link(soup, source_url):
    """Use a clearly labelled public apply link, without visiting its destination."""
    candidates = []
    for anchor in soup.select("a[href]"):
        href = urljoin(source_url, anchor["href"])
        host = urlparse(href).netloc
        if not re.search(r"\bapply\b", anchor.get_text(" ", strip=True), re.I):
            continue
        if urlparse(href).scheme not in {"http", "https"} or host == urlparse(source_url).netloc:
            continue
        if any(social in host for social in ["facebook", "twitter", "whatsapp", "wa.me", "linkedin", "t.me"]):
            continue
        candidates.append(href)
    return candidates[0] if len(set(candidates)) == 1 else source_url


def parse_html(html, url, mode):
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            nodes = list(json_nodes(json.loads(script.get_text())))
        except (ValueError, TypeError):
            continue
        for node in nodes:
            if "JobPosting" not in ([node.get("@type")] if isinstance(node.get("@type"), str) else node.get("@type", [])):
                continue
            org = node.get("hiringOrganization") or {}
            location = node.get("jobLocation") or {}
            if isinstance(location, list):
                location = location[0] if location else {}
            address = location.get("address") or {}
            body = clean(node.get("description"))
            return dict(title=clean(node.get("title")), employer=clean(org.get("name")), location=clean(address.get("addressLocality") or address.get("addressRegion")), posting_text=body, deadline_at=min((d for d in [deadline(node.get("validThrough")), explicit_deadline(body)] if d), default=None), application_url=application_link(soup,url))
    if mode == "microdata":
        def prop(name):
            element = soup.select_one(f'[itemprop="{name}"]')
            return element.get("content") or element.get_text(" ", strip=True) if element else ""
        org = soup.select_one('[itemprop="hiringOrganization"] [itemprop="name"]')
        return dict(title=prop("title"), employer=org.get_text(" ", strip=True) if org else "", location=prop("addressRegion"), posting_text=prop("description"), deadline_at=deadline(prop("validThrough")), application_url=url)
    if mode == "move":
        title = soup.select_one("h2")
        body = soup.get_text(" ", strip=True)
        company = re.search(r"Company:\s*(.*?)\s+Apply Before:", body)
        close = re.search(r"Apply Before:\s*([A-Za-z]+ \d{1,2}, \d{4})", body)
        location = re.search(r"Job Detail Location:\s*(.*?)\s+Company:", body)
        return dict(title=title.get_text(" ", strip=True) if title else "", employer=company[1] if company else "", location=location[1] if location else "", posting_text=body.split("Job Description", 1)[-1].split("Company Overview", 1)[0], deadline_at=deadline(close[1]) if close else None, application_url=url)
    if mode == "leo":
        title = soup.select_one("h1.entry-title")
        body = soup.select_one(".entry-content")
        title = title.get_text(" ", strip=True) if title else ""
        if re.search(r"called for|interview|selection|results|\d+.*(?:various|government).*jobs", title, re.I):
            return None
        body = body.get_text(" ", strip=True) if body else ""
        org = re.search(r"\bat\s+(.+?)(?:\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+20\d{2}|$)", title, re.I)
        return dict(title=title, employer=org[1] if org else "", location="Tanzania", posting_text=body, deadline_at=explicit_deadline(body), application_url=url)
    return None


def next_page(soup, current):
    page = urlparse(current)
    listing = re.sub(r"/page/\d+$", "", page.path.rstrip("/"))
    if page.netloc == "www.jobwebtanzania.com" and not listing:
        listing = "/jobs"

    marked = soup.select('a[rel="next"][href], a.next.page-numbers[href]')
    candidates = list(marked)
    candidates.extend(
        anchor for anchor in soup.select("a[href]")
        if re.fullmatch(r"(?:next(?: page)?|older(?: posts)?)(?:\s*[»›→>]+)?",
                        anchor.get_text(" ", strip=True), re.I)
    )
    for anchor in candidates:
        href = anchor["href"].strip()
        if not href or href.startswith("#"):
            continue
        url = urljoin(current, href)
        target = urlparse(url)
        target_listing = re.sub(r"/page/\d+$", "", target.path.rstrip("/"))
        if target.scheme == page.scheme and target.netloc == page.netloc and target_listing == listing:
            return target._replace(fragment="").geturl()
    return None


def canonical_work_link(link):
    u = urlparse(link)
    return u._replace(query="", fragment="").geturl()


def listing_links(soup, url, client, mode, seen_jobs, report):
    if mode == "market":
        links = [urljoin(url, "/jobs/details-api/" + m) for row in soup.select("tr[onclick]") for m in re.findall(r"openJobDetailsModal\('(\d+)'\)", row["onclick"])]
    elif mode in {"ajiracotz", "work"}:
        selector = 'article.maf-card a[href*="/jobs/"]' if mode == "ajiracotz" else "a.job-tile[href]"
        links = [urljoin(url, a["href"]) for a in soup.select(selector)]
        if not links:
            raise ValueError("Listing page has no recognizable job links")
        if mode == "work":
            links = [canonical_work_link(link) for link in links
                     if re.fullmatch(r"/en/jobs/[^/]+/?", urlparse(link).path)]
    elif mode == "microdata":
        links = []
        for card in soup.select(".js-data"):
            anchor = card.select_one('a[href*="job-detail/"]')
            if not anchor:
                continue
            link = urljoin(url, anchor["href"])
            match = re.search(r"Deadline of this Job:\s*(\w+, \w+ \d{1,2} \d{4})",
                              card.get_text(" ", strip=True), re.I)
            closes = deadline(match[1]) if match else None
            if closes and closes < datetime.now(EAT) and link not in seen_jobs:
                seen_jobs.add(link)
                report["discovered"] += 1
                report["expired_or_closed"] += 1
            else:
                links.append(link)
    elif client.host in {"www.jobwebtanzania.com", "mabumbe.com"}:
        links = []
        is_jobweb = client.host == "www.jobwebtanzania.com"
        cards = soup.select("li.job" if is_jobweb else "article.mt4-card")
        if not cards:
            raise ValueError("Listing page has no recognizable job cards")
        for card in cards:
            anchor = card.select_one('a[href*="/jobs/"]' if is_jobweb else 'h3 a[href]')
            if not anchor:
                raise ValueError("Job card has no detail link")
            link = urljoin(url, anchor["href"])
            if link in seen_jobs:
                continue
            label = card.get_text(" ", strip=True)
            if is_jobweb:
                closes = explicit_deadline(label)
            else:
                match = re.search(r"\bCloses (\d{1,2} [A-Za-z]+ \d{4})\b", label, re.I)
                closes = deadline(match[1]) if match else None
            if closes and closes.date() < datetime.now(EAT).date():
                seen_jobs.add(link)
                report["discovered"] += 1
                report["expired_or_closed"] += 1
            else:
                links.append(link)
        if is_jobweb:
            for anchor in soup.select('a[href]'):
                href = urljoin(url, anchor["href"])
                if re.fullmatch(r"/jobs/[^/]+/?", urlparse(href).path):
                    links.append(href)
    else:
        selector = "a[href]" if "jobwebtanzania" in client.host else "h2 a[href],h3 a[href]"
        links = [urljoin(url, a["href"]) for a in soup.select(selector) if re.search(r"/jobs?/[^/?#]+", a["href"]) and not re.search(r"/jobs/(?:at|page|category|location)/", a["href"])]
    links = list(dict.fromkeys(links))
    return links


def parse_detail(response, link, mode, report):
    if mode == "market":
        data = response.json()
        if data.get("is_expired") or data.get("error"):
            report["expired_or_closed"] += 1
            return link, None
        posting = dict(title=data["title"], employer=data.get("company"), location=data.get("location"), posting_text=clean(data.get("description")) + "\n" + clean(data.get("requirements")), deadline_at=deadline(data.get("deadline")), application_url=data.get("apply_url"))
        link = data.get("share_url") or link
    else:
        posting = parse_work_posting(response.text, link) if mode == "work" else parse_html(response.text, link, mode)
    if not posting:
        report["unparsed_or_nonjob"] += 1
    return link, posting


def html_postings(client, url, mode, max_pages, report):
    seen_pages, seen_jobs = set(), set()
    checkpoint_dir = Path(__file__).resolve().parent / "instance" / "scraper"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    checkpoint = checkpoint_dir / ("job-scrape-" + client.host + ".checkpoint.json")
    start_page = 1
    if checkpoint.exists() and not max_pages:
        state = json.loads(checkpoint.read_text())
        url, start_page = state["url"], state["page"]
        seen_jobs = set(state["seen_jobs"])
        report.update(state["report"])
        report["coverage"] = "complete"
        print(f"Resuming {client.host} at page {start_page}", flush=True)
    for page_number in range(start_page, (max_pages or 10000) + 1):
        if not url or url in seen_pages:
            return
        seen_pages.add(url)
        if client.host == "www.zoomtanzania.net":
            query = urlencode(dict(action="civi_jobs_archive_ajax", post_type="jobs", company_id=0,
                                   paged=page_number, item_amount=50, sort_by="recent", jobs_layout="layout-list"))
            url = urljoin(url, "/wp-admin/admin-ajax.php?" + query)
            page = client.get(url).json()
            if not page.get("success") or "jobs_html" not in page:
                raise ValueError("Zoom listing response missing jobs")
            soup = BeautifulSoup(page["jobs_html"], "html.parser")
        else:
            soup = BeautifulSoup(client.get(url).text, "html.parser")
        report["pages"] += 1
        errors_before_page = len(report["errors"])
        links = listing_links(soup, url, client, mode, seen_jobs, report)
        for link in links:
            if link in seen_jobs or urlparse(link).netloc != client.host:
                continue
            seen_jobs.add(link)
            report["discovered"] += 1
            try:
                response = client.get(link)
                link, posting = parse_detail(response, link, mode, report)
                if posting:
                    posting["source_url"] = link
                    yield posting
            except (requests.RequestException, ValueError, KeyError, TypeError) as error:
                if access_failure(error):
                    raise
                report["errors"].append(f"{link}: {type(error).__name__}")
        print(f"{client.host} page {page_number}: {report['discovered']} checked, {report['expired_or_closed']} expired", flush=True)
        upcoming = next_page(soup, url)
        if client.host == "www.zoomtanzania.net" and page_number * 50 < int(page["total_post"]):
            if not links:
                raise ValueError("Empty page before Zoom catalogue end")
            upcoming = f"https://{client.host}/jobs/?page={page_number + 1}"
        if not upcoming and mode == "microdata":
            scroll = soup.select_one("a.scrolltask[data-offset]")
            if scroll:
                upcoming = f"https://{client.host}/index.php?option=com_jsjobs&task=job.getnextjobs&pagenum={scroll['data-offset']}&jt=&cat=&cd="
        if any("ConnectionError" in e or "Timeout" in e for e in report["errors"][errors_before_page:]):
            raise requests.ConnectionError("Page contains failed detail requests; retry from checkpoint")
        if not upcoming:
            checkpoint.unlink(missing_ok=True)
            if mode == "schema" and soup.select_one(".pagination.loadmore"):
                report["coverage"] = "first rendered listing; dynamic pagination needs adapter"
            return
        url = upcoming
        if not max_pages:
            state = dict(url=url, page=page_number + 1, seen_jobs=list(seen_jobs), report=report)
            temporary = checkpoint.with_suffix(".tmp")
            temporary.write_text(json.dumps(state))
            temporary.replace(checkpoint)
    report["coverage"] = "page limit reached" if url else "complete"


def api_postings(client, url, mode, max_pages, report):
    if mode == "portal":
        if not client.robots.can_fetch(USER_AGENT, url):
            raise ValueError("Public vacancy query disallowed")
        query = """query GetVacancies {
            getVacancies {
                id closeDate noOfPost vacancyStatus { isClosed }
                scheme { codeNo emp { name } dutiesResponsibilities qualifications }
            }
        }"""
        response = client.raw(url, method="POST", payload={"query": query})
        if "Just a moment" in response.text[:3000]:
            raise ValueError("Source returned an access challenge")
        response.raise_for_status()
        if response.is_redirect:
            raise ValueError("Unexpected feed redirect")
        result = response.json()
        if result.get("errors"):
            raise ValueError("Public vacancy feed returned errors")
        report["pages"] = 1
        for item in result["data"]["getVacancies"]:
            report["discovered"] += 1
            if item["vacancyStatus"]["isClosed"]:
                report["expired_or_closed"] += 1
                continue
            scheme = item["scheme"]
            # The portal builds its detail links in the browser. Keep the stable
            # advert ID as provenance and send applicants to the public catalogue.
            yield dict(source_url=f"urn:ajiraportal:vacancy:{item['id']}",
                       application_url="https://portal.ajira.go.tz/vacancies",
                       title=scheme["codeNo"], employer=scheme["emp"]["name"],
                       location="", deadline_at=deadline(item["closeDate"]),
                       posting_text="\n".join(clean(scheme[k]) for k in
                                              ("dutiesResponsibilities", "qualifications") if scheme.get(k)))
        return
    if mode == "kazi":
        client.session.headers.update({"Accept": "application/json", "X-Requested-With": "XMLHttpRequest"})
        # The API caps pageSize at 20 and lists the newest adverts first.
        page = 1
        while not max_pages or page <= max_pages:
            data = client.get(f"{url}?page={page}&pageSize=20").json()
            rows = data["results"]["rows"]
            report["pages"] += 1
            if not rows:
                break
            for item in rows:
                report["discovered"] += 1
                if item.get("is_expired") or str(item.get("status")) != "1":
                    report["expired_or_closed"] += 1
                    continue
                name = lambda key: (item.get(key) or {}).get("name") or ""
                # No public per-job page exists; keep the stable ID as provenance.
                yield dict(source_url=f"urn:kaziconnect:job:{item['id']}",
                           application_url="https://kaziconnect.co.tz/all-jobs",
                           title=clean(item.get("title")),
                           employer=clean(item.get("company_name") or item.get("employer")),
                           location=name("location"), deadline_at=deadline(item.get("application_deadline")),
                           posting_text="\n".join(clean(item.get(k)) for k in
                                                  ("job_summary", "duties_and_responsibilities",
                                                   "education_and_other_skills_required") if item.get(k)))
            # Adverts posted over 180 days ago cannot still be open in practice.
            oldest = min(deadline(r["created_on"]) for r in rows)
            if not data.get("next") or (datetime.now(EAT) - oldest).days > 180:
                break
            page += 1
        if max_pages and page > max_pages:
            report["coverage"] = "page limit reached"
        return
    data = client.get(url).json()
    if mode == "cv":
        report["pages"] = 1
        for item in data:
            report["discovered"] += 1
            if item.get("placed") or item.get("closed") or not item.get("accepting_applications"):
                report["expired_or_closed"] += 1
            else:
                report["unknown_deadline"] += 1
        report["coverage"] = "public Tanzania feed has no closing dates; excluded"
        return
    for page in range(1, min(data["totalPages"], max_pages or data["totalPages"]) + 1):
        if page > 1:
            data = client.get(re.sub(r"page=\d+", f"page={page}", url)).json()
        report["pages"] += 1
        for item in data["data"]:
            report["discovered"] += 1
            close = deadline(item.get("dead_line"))
            if not close:
                report["unknown_deadline"] += 1
                continue
            if close <= datetime.now(EAT):
                report["expired_or_closed"] += 1
                continue
            detail = client.get(f"https://{client.host}/api/jobs/{item['id']}").json()["data"]
            if detail.get("hide") or str(detail.get("status")).lower() in {"closed", "expired", "inactive"}:
                report["expired_or_closed"] += 1
                continue
            body = "\n".join(clean(v) for k in ["requirements", "other_requirements"] for row in detail.get(k, []) for field, v in row.items() if isinstance(v, str) and field not in {"created_at", "updated_at"})
            public_url = f"https://www.ekazi.co.tz/jobs?jobId={item['id']}"
            yield dict(source_url=public_url, title=detail.get("title") or (detail.get("position") or {}).get("name"), employer=(detail.get("client") or {}).get("name") if detail.get("show_client_name") else "Employer not disclosed (via eKazi)", location=(detail.get("region") or {}).get("name"), posting_text=body, deadline_at=deadline(detail.get("dead_line")), application_url=public_url)
    if max_pages and data["totalPages"] > max_pages:
        report["coverage"] = "page limit reached"


def save(connection, source, posting):
    keys = identity_keys(posting)
    fields = {k: str(v) if isinstance(v, datetime) else v for k, v in posting.items()}
    with connection.transaction():
        connection.execute("SELECT pg_advisory_xact_lock(731426)")
        matches = connection.execute("SELECT DISTINCT COALESCE(p.duplicate_of,p.id) FROM posting_dedup_keys k JOIN source_postings p ON p.id=k.posting_id WHERE k.key = ANY(%s)", (keys,)).fetchall()
        if len(matches) > 1:
            return "ambiguous"
        existing = matches[0][0] if matches else None
        if existing is None:
            existing = connection.execute("INSERT INTO source_postings (source,source_url,title,employer,location,application_url,facts_text,posting_text,content_hash,deadline_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(source_url) DO UPDATE SET last_seen_at=now(),deadline_at=EXCLUDED.deadline_at RETURNING id", (source, posting["source_url"], posting["title"], posting.get("employer"), posting.get("location"), posting.get("application_url"), json.dumps({"deadline":str(posting["deadline_at"])}), posting["posting_text"], hashlib.sha256(posting["posting_text"].encode()).hexdigest(), posting["deadline_at"])).fetchone()[0]
            outcome = "saved"
        else:
            outcome = "duplicate_linked"
            connection.execute("UPDATE source_postings SET last_seen_at=now() WHERE id=%s", (existing,))
            body = posting["posting_text"]
            content_hash = hashlib.sha256(body.encode()).hexdigest()
            connection.execute(
                """UPDATE source_postings
                   SET title=%s, employer=%s, location=%s, application_url=%s,
                       deadline_at=%s, posting_text=%s,
                       content_changed_at=CASE WHEN content_hash <> %s THEN now() ELSE content_changed_at END,
                       review_status=CASE WHEN content_hash <> %s THEN 'pending_review' ELSE review_status END,
                       content_hash=%s
                   WHERE id=%s AND source_url=%s""",
                (posting["title"], posting.get("employer"), posting.get("location"),
                 posting.get("application_url"), posting["deadline_at"], body,
                 content_hash, content_hash, content_hash, existing, posting["source_url"]),
            )
        connection.execute("INSERT INTO posting_source_observations(source_url,posting_id,source,fields) VALUES (%s,%s,%s,%s) ON CONFLICT(source_url) DO UPDATE SET posting_id=EXCLUDED.posting_id,observed_at=now(),fields=EXCLUDED.fields", (posting["source_url"], existing, source, Jsonb(fields)))
        for key in keys:
            connection.execute("INSERT INTO posting_dedup_keys(key,posting_id) VALUES (%s,%s) ON CONFLICT DO NOTHING", (key,existing))
    return outcome


def new_report(name):
    return dict(source=name,pages=0,discovered=0,saved=0,duplicate_linked=0,ambiguous=0,unknown_deadline=0,expired_or_closed=0,unparsed_or_nonjob=0,errors=[],coverage="complete")


def persist_posting(connection, name, posting, report):
    if not posting.get("deadline_at"):
        report["unknown_deadline"] += 1
        return
    if posting["deadline_at"] <= datetime.now(EAT):
        connection.execute(
            """UPDATE source_postings SET deadline_at=%s, last_seen_at=now()
               WHERE source=%s AND source_url=%s""",
            (posting["deadline_at"], name, posting["source_url"]),
        )
        report["expired_or_closed"] += 1
        return
    if not posting.get("title") or not posting.get("posting_text") or re.match(r"^(?:tender|rfp|request for proposals)\s*:", posting["title"], re.I):
        report["unparsed_or_nonjob"] += 1
        return
    outcome = save(connection,name,posting)
    report[outcome] += 1
    print(f"{name}: {outcome}: {posting['title']}",flush=True)


def run_source(name, database_url, max_pages, *, source_config=None, minimum_delay=2):
    report = new_report(name)
    url, mode = source_config if source_config is not None else SOURCES[name]
    try:
        client = Client(url, minimum_delay)
        iterator = api_postings(client,url,mode,max_pages,report) if mode in {"cv", "ekazi", "portal", "kazi"} else html_postings(client,url,mode,max_pages,report)
        with psycopg.connect(database_url,autocommit=True) as connection:
            for posting in iterator:
                persist_posting(connection, name, posting, report)
    except (requests.RequestException, ValueError, KeyError, TypeError, psycopg.Error) as error:
        if policy := access_failure(error):
            report["access_policy"] = policy
        report["errors"].append(f"Source stopped: {type(error).__name__}: {error}"[:300])
        report["coverage"] = "incomplete"
    if report["errors"]:
        report["coverage"] = "incomplete"
    print(json.dumps(report),flush=True)
    return report


def employer_words(name):
    """Reduce "Perseus Mining (Tanzania) Limited" and "Perseus Mining (Nyanzaga)" to the same words."""
    words = [word for word in normalize(re.sub(r"\(.*?\)", " ", name or "")).split()
             if word not in {"limited", "ltd", "plc", "company", "co"}]
    if words[1:] and words[-1] == "tanzania" and len(" ".join(words[:-1])) >= 3 and words[0] != "air":
        words.pop()
    return words


def same_employer(first, second):
    first, second = sorted((employer_words(first), employer_words(second)), key=len)
    return len("".join(first)) >= 3 and second[:len(first)] == first


def official_copies(jobs, official):
    """Pair board copies with the one job the employer itself lists under the same title and deadline."""
    roles = {}
    for job in jobs:
        role = normalize(re.split(r"\s+(?:jobs?\s+)?at\s+|\s+\|\s+", job[1], flags=re.I)[0])
        roles.setdefault(role, []).append(job)
    pairs = []
    for same_role in roles.values():
        for ident, _, employer, close in same_role:
            if ident not in official:
                continue
            matches = [job for job in same_role if same_employer(employer, job[2]) and abs((close - job[3]).total_seconds()) <= 86400]
            # Two official adverts with one title may be two separate jobs, so leave those alone.
            if sum(job[0] in official for job in matches) == 1:
                pairs += [(job[0], ident) for job in matches if job[0] != ident]
    return pairs


def nmb_portal_copies(jobs):
    """Match NMB board adverts whose shared application page has no stable job ID."""
    groups = {}
    for ident, title, employer, close, source, apply, location in jobs:
        link = urlparse(apply or "")
        if not (link.scheme == "https" and link.netloc == "careers.nmbbank.co.tz"
                and link.path.lower() == "/nmb_career/career.aspx"
                and normalize(employer) in {"nmb bank", "nmb bank plc"}):
            continue
        place = normalize(location)
        if place in {"head office", "nmb head office"}:
            place = "dar es salaam"
        if not place:
            continue
        key = (normalize(title), close.astimezone(EAT).date(), place)
        groups.setdefault(key, []).append((ident, source, bool(link.fragment)))

    for matches in groups.values():
        sources = {source for _, source, _ in matches}
        if len(sources) < 2 or len(sources) != len(matches):
            continue
        target = min(matches, key=lambda job: (not job[2], job[0]))[0]
        for ident, _, _ in matches:
            if ident != target:
                yield ident, target


def workday_deadline_corrections(observations):
    """Use earlier deadlines from the employer feed for the same Workday requisition."""
    for ident, current_url, official_url, official_date, current_deadline in observations:
        requisition = requisition_key(current_url)
        confirmed = deadline(official_date)
        if (requisition and requisition.startswith("workday:") and requisition == requisition_key(official_url)
                and confirmed and (current_deadline is None or confirmed < current_deadline)):
            yield ident, confirmed


def reconcile(connection):
    """Link cross-posts that contain the same role, employer and copied job text."""
    groups = {}
    linked = 0
    with connection.transaction():
        connection.execute("SELECT pg_advisory_xact_lock(731426)")

        def link(duplicate, target):
            connection.execute("UPDATE source_postings SET duplicate_of=%s WHERE id=%s OR duplicate_of=%s",
                               (target, duplicate, duplicate))
            connection.execute("UPDATE posting_dedup_keys SET posting_id=%s WHERE posting_id=%s", (target, duplicate))
            connection.execute("UPDATE posting_source_observations SET posting_id=%s WHERE posting_id=%s", (target, duplicate))

        # The same employer job number is the same job. Keep the copy that stays open longest.
        requisitions = {}
        for ident, apply in connection.execute(
            "SELECT id,application_url FROM current_jobs ORDER BY deadline_at DESC, id"
        ).fetchall():
            requisition = requisition_key(apply)
            if requisition is None:
                continue
            target = requisitions.setdefault(requisition, ident)
            if target != ident:
                link(ident, target)
                linked += 1
            else:
                connection.execute(
                    "INSERT INTO posting_dedup_keys(key,posting_id) VALUES (%s,%s) ON CONFLICT (key) DO NOTHING",
                    (hashlib.sha256(requisition.encode()).hexdigest(), ident),
                )
        workday_observations = connection.execute("""
            SELECT p.id,p.application_url,o.fields->>'application_url',o.fields->>'deadline_at',p.deadline_at
            FROM posting_source_observations o JOIN crawl_sources s ON s.source_key=o.source
            JOIN source_postings p ON p.id=o.posting_id
            WHERE s.category='company' AND s.adapter='workday_tz' AND p.duplicate_of IS NULL
        """).fetchall()
        for ident, confirmed in workday_deadline_corrections(workday_observations):
            connection.execute("""
                UPDATE source_postings SET deadline_at=%s
                WHERE id=%s AND (deadline_at IS NULL OR deadline_at > %s)
            """, (confirmed, ident, confirmed))

        official = {row[0] for row in connection.execute(
            """SELECT o.posting_id FROM posting_source_observations o
               JOIN crawl_sources s ON s.source_key = o.source AND s.category = 'company'"""
        ).fetchall()}
        jobs = connection.execute("SELECT id,title,employer,deadline_at FROM current_jobs ORDER BY id").fetchall()
        for duplicate, target in official_copies(jobs, official):
            link(duplicate, target)
            linked += 1
        bank_jobs = connection.execute("""
            SELECT id,title,employer,deadline_at,source,application_url,location
            FROM current_jobs WHERE application_url LIKE 'https://careers.nmbbank.co.tz/%'
        """).fetchall()
        for duplicate, target in nmb_portal_copies(bank_jobs):
            link(duplicate, target)
            linked += 1
        rows = connection.execute("""
            SELECT id,title,employer,posting_text,deadline_at,source FROM current_jobs ORDER BY id
        """).fetchall()
        for ident, title, employer, body, close, source in rows:
            role = normalize(re.split(r"\s+(?:jobs?\s+)?at\s+|\s+\|\s+", title, flags=re.I)[0])
            org = normalize(re.split(r"\s+[–—]\s+", employer or "")[0])
            org = re.sub(r"\b(?:plc|limited|ltd|tanzania)\b", "", org).strip()
            if not org or "not disclosed" in org or not role:
                continue
            words = normalize(body).split()
            phrases = set(zip(words, words[1:], words[2:], words[3:], words[4:]))
            if len(phrases) < 35:
                continue
            group = groups.setdefault((role, org), [])
            matches = []
            for saved_id, saved_close, saved_source, saved_phrases in group:
                if source == saved_source or abs((close - saved_close).total_seconds()) > 86400:
                    continue
                common = len(phrases & saved_phrases)
                if common >= 30 and common >= 0.65 * min(len(phrases), len(saved_phrases)):
                    matches.append(saved_id)
            if len(matches) != 1:
                group.append((ident, close, source, phrases))
                continue
            target = matches[0]
            link(ident, target)
            linked += 1
    return linked


def initialize_database(database_url):
    with psycopg.connect(database_url) as connection:
        connection.execute(SCHEMA)
        connection.execute("ALTER TABLE source_postings ADD COLUMN IF NOT EXISTS deadline_at timestamptz")
        connection.execute("ALTER TABLE source_postings ADD COLUMN IF NOT EXISTS duplicate_of bigint REFERENCES source_postings(id)")
        connection.execute(ALIAS_SCHEMA)
        # Index existing Work.tz rows before ingesting other sources.
        connection.execute("SELECT pg_advisory_xact_lock(731426)")
        cursor=connection.execute("SELECT id,source_url,title,employer,location,application_url,deadline_at FROM source_postings WHERE deadline_at IS NOT NULL AND duplicate_of IS NULL ORDER BY id")
        for row in cursor.fetchall():
            posting=dict(zip(["id","source_url","title","employer","location","application_url","deadline_at"],row))
            keys=identity_keys(posting)
            matches=connection.execute("SELECT DISTINCT posting_id FROM posting_dedup_keys WHERE key=ANY(%s)",(keys,)).fetchall()
            target=matches[0][0] if len(matches)==1 else posting["id"]
            if target!=posting["id"]:
                connection.execute("UPDATE source_postings SET duplicate_of=%s WHERE id=%s",(target,posting["id"]))
                connection.execute("UPDATE posting_source_observations SET posting_id=%s WHERE posting_id=%s",(target,posting["id"]))
            for key in keys:
                connection.execute("INSERT INTO posting_dedup_keys(key,posting_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",(key,target))
        connection.execute("CREATE OR REPLACE VIEW current_jobs AS SELECT * FROM source_postings WHERE duplicate_of IS NULL AND deadline_at > CURRENT_TIMESTAMP AND title !~* '^(tender|rfp|request for proposals)[[:space:]]*:'")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources",nargs="+",choices=list(SOURCES),default=list(SOURCES))
    parser.add_argument("--max-pages",type=int,default=0,help="0 follows all available pagination")
    parser.add_argument("--reconcile-only", action="store_true", help="Check saved current jobs for cross-posts")
    args=parser.parse_args()
    if not 0 <= args.max_pages <= 10000:
        parser.error("max-pages must be 0–10000")
    load_dotenv(Path(__file__).resolve().parent/".env")
    database_url=os.environ["DATABASE_URL"]
    initialize_database(database_url)
    with psycopg.connect(database_url) as connection:
        print(f"Linked {reconcile(connection)} matching cross-posts", flush=True)
    if args.reconcile_only:
        return
    report_file = Path(__file__).resolve().with_name("scrape_sources_report.json")
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks=[pool.submit(run_source,name,database_url,args.max_pages) for name in args.sources]
        for task in as_completed(tasks):
            result = task.result()
            # A second import can finish another source while this one runs.
            import fcntl
            with report_file.open("a+") as file:
                fcntl.flock(file, fcntl.LOCK_EX)
                file.seek(0)
                reports = {r["source"]: r for r in json.loads(file.read() or "[]")}
                reports[result["source"]] = result
                file.seek(0)
                file.truncate()
                json.dump(list(reports.values()), file, indent=2)
    with psycopg.connect(database_url) as connection:
        print(f"Linked {reconcile(connection)} matching cross-posts", flush=True)
    print("Report written to scrape_sources_report.json")


if __name__=="__main__":
    main()
