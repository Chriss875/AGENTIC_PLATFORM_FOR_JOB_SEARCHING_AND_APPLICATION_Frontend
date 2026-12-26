"""Adapters verified against employer-owned vacancy pages."""

from datetime import datetime, timedelta, timezone
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from scrape_sources import clean, deadline, explicit_deadline, parse_html


DSE_ADAPTER = "dse_tz"
MELIA_ADAPTER = "melia_tz"
SEARCH_ADAPTER = "successfactors_search_tz"
WORKDAY_ADAPTER = "workday_tz"
WORKDAY_PAGES = 5


def dse_links(soup, current):
    main = soup.select_one("main")
    if main is None:
        raise ValueError("DSE careers page has no main content")
    prefix = urlsplit(current).path.rstrip("/") + "/"
    links = {}
    for anchor in main.select("a[href]"):
        url = urlsplit(urljoin(current, anchor["href"]))
        if url.netloc == "dse.co.tz" and url.path.startswith(prefix):
            links[url._replace(query="", fragment="").geturl()] = None
    if not links and "there are no open vacancies" not in main.get_text(" ", strip=True).lower():
        raise ValueError("DSE careers page has no job links or explicit empty state")
    return list(links)


def dse_detail(html, url):
    posting = parse_html(html, url, "schema")
    if posting and posting["title"] and posting["posting_text"]:
        posting["location"] = posting["location"] or "Tanzania"
        return posting
    return None


def search_links(soup, current):
    """Read a SuccessFactors keyword search, which may live under a path such as /ey."""
    page = soup.get_text(" ", strip=True)
    # With no match, these portals list their newest jobs worldwide instead.
    if re.search(r"no open positions matching|no matches this time", page, re.I):
        return []
    host = urlsplit(current).netloc
    links = {}
    for anchor in soup.select("a[href]"):
        url = urlsplit(urljoin(current, anchor["href"]))
        if url.netloc == host and re.fullmatch(r"(?:/[\w-]+)?/job/[^/]+/\d+/?", url.path):
            links[url._replace(query="", fragment="").geturl()] = None
    if not links:
        raise ValueError("Careers search has no recognizable vacancies or empty-results message")
    return list(links)


def street_address_detail(html, url, employer):
    """Read a SuccessFactors job whose country is part of a "City, TZ, postcode" address."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.select_one('[itemprop="title"]')
    description = soup.select_one('[itemprop="description"]')
    if not title or not description:
        return None
    location = None
    for tag in soup.select('meta[itemprop="streetAddress"][content], meta[itemprop="addressCountry"][content]'):
        parts = [part.strip() for part in tag["content"].split(",")]
        country = next((i for i, part in enumerate(parts) if part.lower() in {"tz", "tza", "tanzania"}), None)
        if country is not None:
            city = soup.select_one('meta[itemprop="addressLocality"][content]')
            location = ", ".join(part for part in parts[:country] if part) or (city and city["content"].strip()) or "Tanzania"
            break
    if location is None:
        return None
    close_tag = soup.select_one('meta[itemprop="validThrough"][content]')
    close = close_tag["content"].strip() if close_tag else ""
    try:
        closing_time = datetime.strptime(close, "%a %b %d %H:%M:%S UTC %Y").replace(tzinfo=timezone.utc)
    except ValueError:
        closing_time = deadline(close)
    body = description.get_text(" ", strip=True)
    return {
        "title": title.get_text(" ", strip=True),
        "employer": employer,
        "location": location,
        "posting_text": body,
        "deadline_at": min((day for day in (closing_time, explicit_deadline(body)) if day), default=None),
        "application_url": url,
    }


def workday_posting(info, employer):
    """Convert one Workday job record, or return None when it is not open in Tanzania."""
    country = info.get("country") or {}
    places = [country.get("descriptor"), info.get("location"), *(info.get("additionalLocations") or [])]
    if not any("tanzania" in str(place or "").lower() for place in places):
        return None
    url = info.get("externalUrl")
    if not url or info.get("canApply") is False:
        return None
    body = clean(info.get("jobDescription"))
    # Workday removes a job at the start of endDate, so the last full day to apply is the day before.
    end = deadline(info.get("endDate"))
    last_day = end - timedelta(days=1) if end else None
    return {
        "source_url": url,
        "title": clean(info.get("title")),
        "employer": employer,
        "location": clean(info.get("location")) or "Tanzania",
        "posting_text": body,
        "deadline_at": min((day for day in (last_day, explicit_deadline(body)) if day), default=None),
        "application_url": url,
    }


def workday_postings(client, url, employer, report):
    """Yield Tanzania jobs from the public feed behind a Workday careers page."""
    tenant = client.host.split(".")[0]
    site = urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]
    feed = f"https://{client.host}/wday/cxs/{tenant}/{site}"

    def fetch(address, **request):
        response = client.raw(address, **request)
        response.raise_for_status()
        if response.is_redirect:
            raise ValueError("Unexpected feed redirect")
        return response.json()

    seen, total = set(), None
    for page in range(WORKDAY_PAGES):
        results = fetch(f"{feed}/jobs", method="POST", payload={
            "appliedFacets": {}, "limit": 20, "offset": page * 20, "searchText": "Tanzania",
        })
        report["pages"] += 1
        # Only the first page reports the total.
        total = results["total"] if total is None else total
        for item in results["jobPostings"]:
            path = item.get("externalPath")
            if not path or path in seen:
                continue
            seen.add(path)
            report["discovered"] += 1
            posting = workday_posting(fetch(feed + path)["jobPostingInfo"], employer)
            if posting is None:
                report["unparsed_or_nonjob"] += 1
            else:
                yield posting
        if (page + 1) * 20 >= total:
            return
    report["coverage"] = "page limit reached"
