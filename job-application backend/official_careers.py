"""Adapters verified against employer-owned vacancy pages."""

from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from scrape_sources import deadline, parse_html


DSE_ADAPTER = "dse_tz"
MELIA_ADAPTER = "melia_tz"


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


def melia_detail(html, url, employer):
    soup = BeautifulSoup(html, "html.parser")
    location = soup.select_one('meta[itemprop="streetAddress"][content]')
    title = soup.select_one('[itemprop="title"]')
    description = soup.select_one('[itemprop="description"]')
    if not location or not title or not description:
        return None
    city, separator, country = location["content"].rpartition(",")
    if not separator or country.strip().upper() != "TZ":
        return None
    close_tag = soup.select_one('meta[itemprop="validThrough"][content]')
    close = close_tag["content"].strip() if close_tag else ""
    try:
        closing_time = datetime.strptime(close, "%a %b %d %H:%M:%S UTC %Y").replace(tzinfo=timezone.utc)
    except ValueError:
        closing_time = deadline(close)
    return {
        "title": title.get_text(" ", strip=True),
        "employer": employer,
        "location": city.strip() or "Tanzania",
        "posting_text": description.get_text(" ", strip=True),
        "deadline_at": closing_time,
        "application_url": url,
    }
