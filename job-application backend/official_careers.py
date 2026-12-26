"""Adapters verified against employer-owned vacancy pages."""

from collections import Counter
from datetime import datetime, time, timedelta, timezone
import io
import json
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from pypdf import PdfReader

from scrape_sources import EAT, clean, deadline, explicit_deadline, json_nodes, parse_html


DSE_ADAPTER = "dse_tz"
MELIA_ADAPTER = "melia_tz"
SEARCH_ADAPTER = "successfactors_search_tz"
WORKDAY_ADAPTER = "workday_tz"
ORACLE_ADAPTER = "oracle_tz"
ORACLE_PAGES = 5
ORACLE_PAGE_SIZE = 200
TPC_ADAPTER = "tpc_tz"
NCBA_ADAPTER = "ncba_tz"
WATCH_ADAPTER = "vacancy_watch"
CITI_ADAPTER = "citi_tz"
G4S_ADAPTER = "g4s_tz"
BAYER_ADAPTER = "bayer_tz"
WORKABLE_ADAPTER = "workable_tz"
PERSEUS_ADAPTER = "perseus_pdf_tz"
FEED_ADAPTERS = {ORACLE_ADAPTER, PERSEUS_ADAPTER, TPC_ADAPTER, WORKABLE_ADAPTER, WORKDAY_ADAPTER}
# For pages that can be read but not imported: report what appeared since the last check.
MONITOR_ADAPTER = "page_monitor"
MONITOR_TZ_ADAPTER = "page_monitor_tz"  # Worldwide pages: only lines that name a Tanzanian place.
BROWSER_MONITOR_ADAPTER = "browser_monitor"
BROWSER_MONITOR_TZ_ADAPTER = "browser_monitor_tz"
BROWSER_NEWS_ADAPTER = "browser_monitor_news"  # Company news pages: only lines that mention a vacancy.
BROWSER_MONITORS = {BROWSER_MONITOR_ADAPTER, BROWSER_MONITOR_TZ_ADAPTER, BROWSER_NEWS_ADAPTER}
MONITOR_ADAPTERS = {MONITOR_ADAPTER, MONITOR_TZ_ADAPTER} | BROWSER_MONITORS
VACANCY = re.compile(r"\b(?:vacanc\w*|hiring|recruitment|job opportunit\w*|ajira|nafasi za kazi|internship)\b", re.I)
ATCL_ADAPTER = "atcl_tz"
CORNERSTONE_ADAPTER = "cornerstone_tz"
BROWSER_ADAPTERS = {ATCL_ADAPTER, CORNERSTONE_ADAPTER} | BROWSER_MONITORS
TZ_PLACE = re.compile(
    r"\b(?:Tanzania|Zanzibar|Dar[ -]es[ -]Salaam|Arusha|Mwanza|Dodoma|Mbeya|Moshi|Kilimanjaro|Tanga|Morogoro|"
    r"Mtwara|Tabora|Kigoma|Shinyanga|Geita|Iringa|Serengeti)\b", re.I,
)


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

    seen = set()
    total = None
    page_size = 20
    offset = 0
    while total is None or offset < total:
        results = fetch(f"{feed}/jobs", method="POST", payload={
            "appliedFacets": {}, "limit": page_size, "offset": offset, "searchText": "Tanzania",
        })
        report["pages"] += 1
        # Only the first page consistently reports the total.
        if total is None:
            total = results["total"]
        paths = [
            item["externalPath"] for item in results["jobPostings"]
            if str(item.get("externalPath", "")).startswith("/job/")
        ]
        new_paths = list(dict.fromkeys(path for path in paths if path not in seen))
        if not new_paths and offset < total:
            raise ValueError("Workday pagination returned no new job links before the reported total")
        seen.update(new_paths)
        for path in new_paths:
            report["discovered"] += 1
            posting = workday_posting(fetch(feed + path)["jobPostingInfo"], employer)
            if posting is None:
                report["unparsed_or_nonjob"] += 1
            else:
                yield posting
        offset += len(results["jobPostings"])


def oracle_in_tanzania(job):
    places = job.get("secondaryLocations") or []
    return "TZ" in {job.get("PrimaryLocationCountry"), *(place.get("CountryCode") for place in places)}


def oracle_posting(info, url, employer):
    """Convert one Oracle Recruiting job record."""
    body = "\n".join(text for text in (clean(info.get(field)) for field in (
        "ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr",
    )) if text)
    end = info.get("ExternalPostedEndDate")
    closing_time = datetime.fromisoformat(end) if end else None
    if closing_time and closing_time.time() == time():
        # The advert comes down at midnight, so the last full day to apply is the day before.
        closing_time = datetime.combine(closing_time.date() - timedelta(days=1), time(23, 59, 59), EAT)
    return {
        "source_url": url,
        "title": clean(info.get("Title")),
        "employer": employer,
        "location": clean(info.get("PrimaryLocation")) if info.get("PrimaryLocationCountry") == "TZ" else "Tanzania",
        "posting_text": body,
        "deadline_at": min((day for day in (closing_time, explicit_deadline(body)) if day), default=None),
        "application_url": url,
    }


def oracle_postings(client, url, employer, report):
    """Yield Tanzania jobs from the public feed behind an Oracle Recruiting careers page."""
    site = re.search(r"/sites/([\w-]+)", urlsplit(url).path)
    if not site:
        raise ValueError("Oracle careers URL has no site number")
    site = site[1]
    feed = f"https://{client.host}/hcmRestApi/resources/latest"

    def fetch(address):
        response = client.raw(address)
        response.raise_for_status()
        items = response.json()["items"]
        return items[0] if items else None

    seen = set()
    for page in range(ORACLE_PAGES):
        # Keyword search misses jobs that name the country only as a location, so filter every job here.
        results = fetch(
            f"{feed}/recruitingCEJobRequisitions?onlyData=true&expand=requisitionList.secondaryLocations"
            f"&finder=findReqs;siteNumber={site},limit={ORACLE_PAGE_SIZE},offset={page * ORACLE_PAGE_SIZE},"
            "sortBy=POSTING_DATES_DESC"
        )
        if results is None:
            raise ValueError("Oracle careers feed returned no result set")
        report["pages"] += 1
        for job in results["requisitionList"]:
            if job["Id"] in seen:
                continue
            seen.add(job["Id"])
            if not oracle_in_tanzania(job):
                continue
            report["discovered"] += 1
            info = fetch(
                f"{feed}/recruitingCEJobRequisitionDetails?expand=all&onlyData=true"
                f'&finder=ById;Id="{job["Id"]}",siteNumber={site}'
            )
            if info is None:
                report["unparsed_or_nonjob"] += 1
                continue
            yield oracle_posting(
                info, f"https://{client.host}/hcmUI/CandidateExperience/en/sites/{site}/job/{job['Id']}", employer
            )
        if (page + 1) * ORACLE_PAGE_SIZE >= results["TotalJobsCount"]:
            return
    report["coverage"] = "page limit reached"


def tpc_postings(client, url, employer, report):
    """Yield externally advertised jobs from the grid behind TPC's recruitment page."""
    response = client.raw(f"https://{client.host}/StaffRequisition/GetAdvertisedJobsExternal")
    response.raise_for_status()
    report["pages"] += 1
    for job in response.json()["Data"]:
        report["discovered"] += 1
        closing = re.fullmatch(r"/Date\((\d+)\)/", job.get("ClosingDate") or "")
        # The grid stores a date as local midnight; the job stays open through that day.
        day = datetime.fromtimestamp(int(closing[1]) / 1000, EAT).date() if closing else None
        link = f"{url}?requisition={job['staffRequisitionID']}"
        facts = [
            ("Position", job["PositionTitle"]), ("Department", job.get("Level05")), ("Section", job.get("Level06")),
            ("Employment type", job.get("PartFullTime")), ("Location", job.get("Province")),
            ("Vacancies", job.get("Vacancies")),
        ]
        yield {
            "source_url": link,
            "title": clean(job["PositionTitle"]),
            "employer": employer,
            "location": clean(job.get("Province")) or "Tanzania",
            "posting_text": "\n".join(f"{name}: {value}" for name, value in facts if value),
            "deadline_at": datetime.combine(day, time(23, 59, 59), EAT) if day else None,
            "application_url": link,
        }


def ncba_links(soup, current):
    host = urlsplit(current).netloc
    links = {}
    for anchor in soup.select("a[href]"):
        url = urlsplit(urljoin(current, anchor["href"]))
        if url.netloc == host and re.fullmatch(r"/blog/job/[\w-]+/?", url.path):
            links[url._replace(query="", fragment="").geturl()] = None
    if not links:
        raise ValueError("NCBA careers page has no recognizable job links")
    return list(links)


def ncba_detail(html, url, employer):
    """Read an NCBA Group advert, keeping only those whose stated country is Tanzania."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.select("script, style, header, footer, nav"):
        tag.decompose()
    title = soup.select_one("h1")
    if title is None:
        return None
    section = title
    while section.parent is not None and "Closing on:" not in section.get_text(" "):
        section = section.parent
    body = section.get_text(" ", strip=True)
    country = re.search(r"Country:\s*(\w+)", body)
    if not country or country[1].lower() != "tanzania":
        return None
    closing = re.search(r"Closing on:\s*(\d{1,2} [A-Za-z]+ \d{4})", body)
    return {
        "title": title.get_text(" ", strip=True),
        "employer": employer,
        "location": "Tanzania",
        "posting_text": body,
        "deadline_at": deadline(closing[1]) if closing else None,
        "application_url": url,
    }


def bayer_links(html, current):
    """Read Bayer's published job results after its Tanzania country filter is applied."""
    marker = re.search(r"window\.__PRELOAD_STATE__\s*=\s*(\{)", html)
    if not marker:
        raise ValueError("Bayer's public search state is missing")
    data = json.JSONDecoder().raw_decode(html, marker.start(1))[0]["jobSearch"]
    if data["params"].get("filter", {}).get("country") != ["Tanzania, United Republic of"]:
        raise ValueError("Bayer did not apply the Tanzania country filter")
    jobs = data["jobs"]
    if data.get("isLoading") or len(jobs) != data["totalJob"]:
        raise ValueError("Bayer's Tanzania search returned an incomplete result set")
    links = {}
    for job in jobs:
        if not any(place.get("countryAbbr") == "TZ" for place in job["locations"]):
            raise ValueError("Bayer returned a job outside Tanzania")
        link = urlsplit(urljoin(current, "/" + job["originalURL"].lstrip("/")))
        if not re.fullmatch(r"/[^/]+/job/JR\d+/?", link.path):
            raise ValueError("Bayer returned an unrecognized job link")
        links[link._replace(query="", fragment="").geturl()] = None
    return list(links)


def talentbrew_links(soup, current, location):
    """Read verified location results from an employer's public TalentBrew search."""
    results = soup.select_one("#search-results")
    listing = results.select_one("#search-results-list") if results else None
    count = results.get("data-total-job-results", "") if results else ""
    heading = results.select_one("h2.sr-heading, #search-results-headline-label") if results else None
    if (listing is None or not count.isdecimal() or heading is None
            or not re.fullmatch(rf"(?:{count} )?jobs? in {re.escape(location)}", heading.get_text(" ", strip=True), re.I)):
        raise ValueError("The careers search did not return a recognized location result count")
    if location == "Tanzania" and results.get("data-facet-term") != "149590":
        raise ValueError("The careers search did not apply the Tanzania country filter")
    if count == "0":
        if not listing.select_one("#no-results"):
            raise ValueError("The careers search has no explicit empty state")
        return []
    links = {}
    host = urlsplit(current).netloc
    for anchor in listing.select("a[href]"):
        link = urlsplit(urljoin(current, anchor["href"]))
        if link.scheme == "https" and link.netloc == host and re.fullmatch(r"(?:/en)?/job/[^/]+/[^/]+/\d+/\d+/?", link.path):
            links[link._replace(query="", fragment="").geturl()] = None
    if len(links) != int(count):
        raise ValueError("The careers job count does not match the available links; check pagination")
    return list(links)


def watch_links(soup, current):
    """Confirm a page still says it has no vacancies, and fail visibly on the day it stops saying so."""
    page = soup.get_text(" ", strip=True)
    if re.search(r"no open positions? available|do not have any job (?:opportunities|vacancies)|no jobs found", page, re.I):
        return []
    raise ValueError("The no-vacancies message is gone; jobs may be open and need a parser")


def workable_postings(client, url, employer, report):
    """Yield Tanzania jobs from a Workable account; most have no closing date, which the importer rejects."""
    account = urlsplit(url).path.strip("/").split("/")[0]
    base = f"https://{client.host}/api"

    def fetch(address, **request):
        response = client.raw(address, **request)
        response.raise_for_status()
        return response.json()

    results = fetch(f"{base}/v3/accounts/{account}/jobs", method="POST", payload={"query": "Tanzania"})
    report["pages"] += 1
    if results.get("nextPage"):
        report["coverage"] = "page limit reached"
    for job in results["results"]:
        if "TZ" not in {place.get("countryCode") for place in [job["location"], *(job.get("locations") or [])]}:
            continue
        report["discovered"] += 1
        info = fetch(f"{base}/v2/accounts/{account}/jobs/{job['shortcode']}")
        body = "\n".join(text for text in (clean(info.get(field)) for field in ("description", "requirements", "benefits")) if text)
        link = f"https://{client.host}/{account}/j/{job['shortcode']}/"
        yield {
            "source_url": link,
            "title": clean(job["title"]),
            "employer": employer,
            "location": clean(job["location"].get("city")) or "Tanzania",
            "posting_text": body,
            "deadline_at": explicit_deadline(body),
            "application_url": link,
        }


def monitor_items(html, url, mode):
    """List the lines and job links on a careers page so that two checks can be compared."""
    results = re.search(r'"eagerLoadRefineSearch":(?=\{)', html)
    if results:
        # Phenom portals keep their search results in a script; no match is a valid empty result.
        search = json.JSONDecoder().raw_decode(html, results.end())[0]
        return [f"{job['title']} ({job.get('city') or 'Tanzania'}, {job.get('jobId')})"
                for job in search["data"]["jobs"] if job.get("country") == "Tanzania"]
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.select("script, style, noscript, nav, header, footer, select"):
        tag.decompose()
    lines = [" ".join(line.split()) for line in soup.get_text("\n").split("\n")]
    # Relative dates and bare numbers change daily without any new advert.
    lines = [line[:200] for line in lines if re.search(r"[A-Za-z]{3}", line) and not re.search(r"\bago\b", line)]
    if not lines:
        raise ValueError("Careers page has no readable text to monitor")
    if mode in {MONITOR_TZ_ADAPTER, BROWSER_MONITOR_TZ_ADAPTER}:
        return [line for line in lines if TZ_PLACE.search(line)]
    if mode == BROWSER_NEWS_ADAPTER:
        return [line for line in lines if VACANCY.search(line)]
    links = {urljoin(url, anchor["href"]).split("#")[0].split("?")[0] for anchor in soup.select("a[href]")}
    return lines + sorted(link for link in links if re.search(r"/(?:jobs?|vacanc\w*|careers?)/.|vacanc|\.pdf$", link, re.I))


def monitored_postings(html, seed, employer):
    """Read employer-published JobPosting records embedded on a monitored site."""
    soup = BeautifulSoup(html, "html.parser")
    seed_url = urlsplit(seed)
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.get_text())
        except ValueError:
            continue
        for job in json_nodes(data):
            types = job.get("@type")
            if types != "JobPosting" and not (isinstance(types, list) and "JobPosting" in types):
                continue
            raw_url = job.get("url")
            if not isinstance(raw_url, str) or not raw_url.strip():
                continue
            link = urlsplit(urljoin(seed, raw_url))._replace(fragment="")
            if link.scheme != "https" or link.netloc != seed_url.netloc:
                continue
            if (link.path.rstrip("/"), link.query) == (seed_url.path.rstrip("/"), seed_url.query):
                continue

            locations = job.get("jobLocation")
            if not isinstance(locations, list):
                locations = [locations]
            location = None
            for place in locations:
                address = place.get("address") if isinstance(place, dict) else None
                if not isinstance(address, dict):
                    continue
                country = address.get("addressCountry")
                if isinstance(country, dict):
                    country = country.get("name")
                if str(country).strip().casefold() in {"tz", "tza", "tanzania", "united republic of tanzania"}:
                    location = clean(address.get("addressLocality")) or "Tanzania"
                    break
            if not location:
                continue

            title = clean(job.get("title"))
            body = clean(job.get("description"))
            if not title or not body:
                continue
            closing_time = min(
                (date for date in (deadline(job.get("validThrough")), explicit_deadline(body)) if date),
                default=None,
            )
            yield {
                "source_url": link.geturl(),
                "application_url": link.geturl(),
                "title": title,
                "employer": employer,
                "location": location,
                "posting_text": body,
                "deadline_at": closing_time,
            }


def added_items(items, previous):
    """Return what the page gained, counting repeats such as a second "Dar es Salaam" row."""
    return list((Counter(items) - Counter(previous)).elements())


def atcl_links(soup, current):
    """List Air Tanzania's open positions and check that none are missing from the page."""
    count = re.search(r"(\d+) positions? open", soup.get_text(" ", strip=True))
    links = {}
    for anchor in soup.select("a[href]"):
        url = urljoin(current, anchor["href"])
        if re.fullmatch(r"/vacancies/[0-9a-f-]{36}", urlsplit(url).path):
            links[url] = None
    if count is None or int(count[1]) != len(links):
        raise ValueError("Air Tanzania's listed position count does not match its job links")
    return list(links)


def atcl_detail(html, url, employer):
    soup = BeautifulSoup(html, "html.parser")
    title = soup.select_one("h1, h2")
    if title is None:
        return None
    page = soup.get_text("\n", strip=True)
    body = page[page.find(title.get_text("\n", strip=True)):]
    closing = re.search(r"Deadline:\s*(\d{1,2} [A-Za-z]+),? (\d{4})", body)
    location = re.search(r"Closes in[^\n]*\n([^\n]+)", body)
    return {
        "title": re.sub(r"\s+-\s+\d+ Posts?$", "", title.get_text(" ", strip=True)),
        "employer": employer,
        "location": location[1] if location else "Tanzania",
        "posting_text": body,
        "deadline_at": deadline(f"{closing[1]} {closing[2]}") if closing else None,
        "application_url": url,
    }


def cornerstone_postings(replies, url, employer, report):
    """Yield Tanzania jobs from the search replies a Cornerstone careers page receives."""
    replies = [reply["data"] for reply in replies if "requisitions" in (reply.get("data") or {})]
    if not replies:
        raise ValueError("Cornerstone careers page returned no search results")
    page = urlsplit(url)
    jobs = {job["requisitionId"]: job for reply in replies for job in reply["requisitions"]}
    report["pages"] += 1
    if len(jobs) < max(reply["totalCount"] for reply in replies):
        report["coverage"] = "page limit reached"
    for number, job in jobs.items():
        if "TZ" not in {place.get("country") for place in job.get("locations") or []}:
            continue
        report["discovered"] += 1
        title = clean(job["displayJobTitle"])
        body = clean(job.get("externalDescription"))
        if "INTERNAL JOB DESCRIPTION" in body.upper()[:60]:
            body = ""
        # The posting comes down on its expiry date, so the last full day to apply is the day before.
        expiry = deadline(job.get("postingExpirationDate"))
        link = f"https://{page.netloc}{page.path.rstrip('/')}/requisition/{number}?c={page.netloc.split('.')[0]}"
        yield {
            "source_url": link,
            "title": title,
            "employer": employer,
            "location": "Tanzania",
            "posting_text": body or f"{title}\nReference: req{number}\nSee the employer's page for the full description.",
            "deadline_at": expiry - timedelta(days=1) if expiry else None,
            "application_url": link,
        }


def perseus_posting(text, title, url, employer):
    """Read one Perseus advert from its PDF text, or return None when the job is outside Tanzania."""
    body = " ".join(text.split())
    location = re.search(r"Location:\s*(.{0,80}?Tanzania)", body)
    if not location:
        return None
    closing = re.search(r"Applications close on (\d{1,2}(?:st|nd|rd|th)? [A-Za-z]+ \d{4})", body)
    return {
        "source_url": url,
        "title": title,
        "employer": employer,
        "location": location[1],
        "posting_text": body,
        "deadline_at": deadline(closing[1]) if closing else None,
        "application_url": url,
    }


def perseus_postings(client, url, employer, report):
    """Yield Tanzania jobs from the PDF adverts on Perseus Mining's opportunities page."""
    soup = BeautifulSoup(client.get(url).text, "html.parser")
    report["pages"] += 1
    if "Current Opportunities" not in soup.get_text(" ", strip=True):
        raise ValueError("Perseus opportunities page has changed")
    for tag in soup.select("header, footer, nav"):
        tag.decompose()
    adverts = {urljoin(url, anchor["href"]): anchor.get_text(" ", strip=True)
               for anchor in soup.select("a[href]") if anchor["href"].lower().endswith(".pdf")}
    for link, title in adverts.items():
        report["discovered"] += 1
        pages = PdfReader(io.BytesIO(client.get(link).content)).pages
        posting = perseus_posting(" ".join(page.extract_text() or "" for page in pages), title, link, employer)
        if posting is None:
            report["unparsed_or_nonjob"] += 1
        else:
            yield posting
