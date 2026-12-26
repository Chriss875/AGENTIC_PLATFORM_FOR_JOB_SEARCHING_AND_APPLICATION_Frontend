import argparse
import hashlib
import json
import os
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import psycopg
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from dotenv import load_dotenv


BASE = "https://work.tz"
USER_AGENT = "jobhuntingapplication/0.1"
MAX_BYTES = 3_000_000
EAT = ZoneInfo("Africa/Dar_es_Salaam")
SCHEMA = """
CREATE TABLE IF NOT EXISTS source_postings (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source text NOT NULL,
    source_url text NOT NULL UNIQUE,
    title text NOT NULL,
    employer text,
    location text,
    application_url text,
    facts_text text NOT NULL,
    posting_text text NOT NULL,
    content_hash text NOT NULL,
    deadline_at timestamptz,
    review_status text NOT NULL DEFAULT 'pending_review',
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_seen_at timestamptz NOT NULL DEFAULT now(),
    content_changed_at timestamptz NOT NULL DEFAULT now()
);
"""
UPSERT = """
INSERT INTO source_postings
    (source, source_url, title, employer, location, application_url,
     facts_text, posting_text, content_hash, deadline_at)
VALUES ('work.tz', %(source_url)s, %(title)s, %(employer)s, %(location)s,
        %(application_url)s, %(facts_text)s, %(posting_text)s, %(content_hash)s, %(deadline_at)s)
ON CONFLICT (source_url) DO UPDATE SET
    title = EXCLUDED.title,
    employer = EXCLUDED.employer,
    location = EXCLUDED.location,
    application_url = EXCLUDED.application_url,
    facts_text = EXCLUDED.facts_text,
    posting_text = EXCLUDED.posting_text,
    deadline_at = EXCLUDED.deadline_at,
    last_seen_at = now(),
    content_changed_at = CASE
        WHEN source_postings.content_hash <> EXCLUDED.content_hash THEN now()
        ELSE source_postings.content_changed_at END,
    review_status = CASE
        WHEN source_postings.content_hash <> EXCLUDED.content_hash THEN 'pending_review'
        ELSE source_postings.review_status END,
    content_hash = EXCLUDED.content_hash;
"""


def fetch(session, url):
    """Fetch only the fixed public source, following same-host redirects."""
    for _ in range(5):
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != "work.tz":
            raise ValueError("Refusing an off-site crawl URL")
        time.sleep(2)
        with session.get(url, timeout=(10, 30), allow_redirects=False, stream=True) as response:
            if response.is_redirect:
                url = urljoin(url, response.headers["Location"])
                continue
            response.raise_for_status()
            body = bytearray()
            for chunk in response.iter_content(65536):
                body.extend(chunk)
                if len(body) > MAX_BYTES:
                    raise ValueError("Source response exceeds 3 MB")
            return body.decode(response.encoding or "utf-8", errors="replace")
    raise ValueError("Too many redirects")


def discover(html):
    """Use vacancy tiles instead of navigation/category links."""
    soup = BeautifulSoup(html, "html.parser")
    urls = []
    for anchor in soup.select("a.job-tile[href]"):
        url = urljoin(BASE, anchor["href"]).split("#")[0].split("?")[0]
        if url.startswith(BASE + "/en/jobs/") and url not in urls:
            urls.append(url)
    if not urls:
        raise ValueError("No job tiles found; inspect the source markup before continuing")
    return urls


def parse_deadline(value):
    """Accept only the source's explicit English date, time and EAT timezone."""
    match = re.search(
        r"Closes\s+([A-Za-z]+,\s+\d{1,2}\s+[A-Za-z]+\s+\d{4},\s+\d{2}:\d{2})\s+EAT",
        " ".join(value.split()),
    )
    if match is None:
        return None
    try:
        return datetime.strptime(match[1], "%A, %d %B %Y, %H:%M").replace(tzinfo=EAT)
    except ValueError:
        return None


def parse_posting(html, url):
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one(".job-detail-heading h1")
    description = soup.select_one(".role-description")
    apply_link = soup.select_one("a.job-apply-link[data-employer]")
    facts = soup.select_one(".job-facts")
    if heading is None or description is None or apply_link is None:
        raise ValueError("Expected vacancy fields are missing; source layout may have changed")
    for element in description.select("script, style"):
        element.decompose()
    posting = {
        "source_url": url,
        "title": heading.get_text(" ", strip=True),
        "employer": apply_link.get("data-employer"),
        "location": apply_link.get("data-county"),
        "application_url": urljoin(url, apply_link.get("href", "")),
        "facts_text": facts.get_text("\n", strip=True) if facts else "",
        "posting_text": description.get_text("\n", strip=True),
    }
    if not posting["title"] or not posting["posting_text"]:
        raise ValueError("Title or description is empty")
    # Hash content, excluding crawl time, so repeated imports are stable.
    content = json.dumps(posting, sort_keys=True, ensure_ascii=False)
    posting["content_hash"] = hashlib.sha256(content.encode()).hexdigest()
    posting["deadline_at"] = parse_deadline(posting["facts_text"])
    return posting


def current_postings(start_page=1):
    """Traverse catalogue pages and fetch only adverts with a future deadline."""
    seen_pages = set()
    seen_jobs = set()
    counters = {"discovered": 0, "expired": 0, "unknown_deadline": 0, "eligible": 0, "failed": 0}
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        retries = Retry(total=3, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=["GET"])
        session.mount("https://", HTTPAdapter(max_retries=retries))
        robots = RobotFileParser()
        robots.parse(fetch(session, BASE + "/robots.txt").splitlines())
        delay = max(2, robots.crawl_delay(USER_AGENT) or 0)

        def allowed_fetch(url):
            if not robots.can_fetch(USER_AGENT, url):
                raise ValueError("Source robots policy disallows " + url)
            time.sleep(delay)
            return fetch(session, url)

        page_url = BASE + "/en/jobs/" if start_page == 1 else f"{BASE}/en/jobs/page/{start_page}/"
        while page_url:
            if page_url in seen_pages or len(seen_pages) >= 100:
                raise ValueError("Pagination loop or page safety limit reached; import incomplete")
            seen_pages.add(page_url)
            soup = BeautifulSoup(allowed_fetch(page_url), "html.parser")
            tiles = soup.select("a.job-tile[href]")
            if not tiles:
                raise ValueError("Catalogue has no job tiles; inspect source layout")
            print(f"Catalogue page {start_page + len(seen_pages) - 1}", flush=True)
            for tile in tiles:
                url = urljoin(BASE, tile["href"]).split("#")[0].split("?")[0]
                if not url.startswith(BASE + "/en/jobs/") or url in seen_jobs:
                    continue
                seen_jobs.add(url)
                counters["discovered"] += 1
                deadline_node = tile.select_one(".job-tile-deadline")
                deadline = parse_deadline(deadline_node.get_text(" ", strip=True)) if deadline_node else None
                if deadline is None:
                    counters["unknown_deadline"] += 1
                    continue
                if deadline <= datetime.now(EAT):
                    counters["expired"] += 1
                    continue
                try:
                    posting = parse_posting(allowed_fetch(url), url)
                except (requests.RequestException, ValueError) as error:
                    counters["failed"] += 1
                    print(f"FAILED {url}: {error}", flush=True)
                    continue
                # The detail page controls eligibility if it disagrees with the tile.
                if posting["deadline_at"] is None:
                    counters["unknown_deadline"] += 1
                    continue
                if posting["deadline_at"] <= datetime.now(EAT):
                    counters["expired"] += 1
                    continue
                counters["eligible"] += 1
                yield posting
            next_links = [a for a in soup.select("a[href]") if a.get_text(" ", strip=True) == "Next"]
            page_url = urljoin(BASE, next_links[0]["href"]).split("#")[0] if next_links else None
        print("Catalogue complete:", json.dumps(counters), flush=True)


def scrape(limit):
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        robots = RobotFileParser()
        robots.parse(fetch(session, BASE + "/robots.txt").splitlines())
        delay = max(2, robots.crawl_delay(USER_AGENT) or 0)
        if not robots.can_fetch(USER_AGENT, BASE + "/en/"):
            raise ValueError("Source robots policy disallows discovery")
        time.sleep(delay)
        urls = discover(fetch(session, BASE + "/en/"))[:limit]
        for url in urls:
            if not robots.can_fetch(USER_AGENT, url):
                raise ValueError("Source robots policy disallows a vacancy page")
            time.sleep(delay)
            yield parse_posting(fetch(session, url), url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init-db", "preview", "import", "import-current"])
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--start-page", type=int, default=1, help="Resume import-current at a catalogue page")
    args = parser.parse_args()
    if not 1 <= args.limit <= 10:
        parser.error("--limit must be between 1 and 10 for this learning adapter")
    if not 1 <= args.start_page <= 100:
        parser.error("--start-page must be between 1 and 100")
    load_dotenv()
    if args.command == "preview":
        for posting in scrape(args.limit):
            print(json.dumps(posting, ensure_ascii=False, indent=2, default=str))
        return
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        parser.error("Set DATABASE_URL in .env first")
    # All inserts commit together. A fetch/parse failure rolls this import back.
    with psycopg.connect(database_url) as connection:
        connection.execute(SCHEMA)
        connection.execute("ALTER TABLE source_postings ADD COLUMN IF NOT EXISTS deadline_at timestamptz")
        connection.commit()
        if args.command == "init-db":
            connection.execute(SCHEMA)
            print("Created source_postings table")
        elif args.command == "import-current":
            count = 0
            for posting in current_postings(args.start_page):
                # Commit per posting, so completed work survives a later network failure.
                if posting["deadline_at"] <= datetime.now(EAT):
                    continue
                connection.execute(UPSERT, posting)
                connection.commit()
                count += 1
                print(f"Saved {count}: {posting['title']} | closes {posting['deadline_at']}", flush=True)
            print(f"Saved/updated {count} postings with future deadlines. Review is still required.")
        else:
            count = 0
            for posting in scrape(args.limit):
                connection.execute(UPSERT, posting)
                count += 1
                print("Processed:", posting["title"])
            print(f"Imported {count} postings pending review")


if __name__ == "__main__":
    try:
        main()
    except (requests.RequestException, psycopg.Error, ValueError) as error:
        raise SystemExit(f"Import stopped ({type(error).__name__}). Check source access, layout, and database connection.") from error
