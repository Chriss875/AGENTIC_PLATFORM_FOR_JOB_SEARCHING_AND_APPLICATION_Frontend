"""Read public SAP SuccessFactors vacancies that explicitly identify Tanzania."""

from datetime import datetime, timezone
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from scrape_sources import deadline, explicit_deadline


ADAPTER = "successfactors_tz"


def successfactors_links(soup, current):
    host = urlsplit(current).netloc
    links = {}
    for anchor in soup.select('a[href^="/job/"]'):
        url = urlsplit(urljoin(current, anchor["href"]))
        if url.netloc == host and re.fullmatch(r"/job/[^/]+/\d+/?", url.path):
            links[url._replace(query="", fragment="").geturl()] = None
    if not links and not re.search(r"\b(?:no jobs found|no matching (?:jobs|results)|0 open positions|results\s+0\s*[–-]\s*0)\b",
                                   soup.get_text(" ", strip=True), re.I):
        raise ValueError("Careers page has no recognizable vacancies or empty-results message")
    return list(links)


def successfactors_detail(html, url, employer):
    soup = BeautifulSoup(html, "html.parser")

    def field(name):
        element = soup.select_one(f'[itemprop="{name}"]')
        return (element.get("content") or element.get_text(" ", strip=True)) if element else ""

    if field("addressCountry").strip().lower() not in {"tz", "tza", "tanzania", "tanzania, united republic of"}:
        return None
    body = field("description")
    title = field("title")
    if not title or not body:
        return None

    published_close = field("validThrough")
    if re.search(r" UTC [0-9]{4}$", published_close):
        try:
            structured_close = datetime.strptime(published_close, "%a %b %d %H:%M:%S UTC %Y").replace(tzinfo=timezone.utc)
        except ValueError:
            structured_close = None
    else:
        structured_close = deadline(published_close)
    stated_close = explicit_deadline(body)
    closing_time = min((value for value in (structured_close, stated_close) if value), default=None)
    return {
        "title": title,
        "employer": employer,
        "location": field("addressLocality") or "Tanzania",
        "posting_text": body,
        "deadline_at": closing_time,
        "application_url": url,
    }
