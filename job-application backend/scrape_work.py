import argparse
import hashlib
import json
import os
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import psycopg
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv


BASE = "https://work.tz"
USER_AGENT = "RafikiLearningBot/0.1"
MAX_BYTES = 3_000_000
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
    review_status text NOT NULL DEFAULT 'pending_review',
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_seen_at timestamptz NOT NULL DEFAULT now(),
    content_changed_at timestamptz NOT NULL DEFAULT now()
);
"""
UPSERT = """
INSERT INTO source_postings
    (source, source_url, title, employer, location, application_url,
     facts_text, posting_text, content_hash)
VALUES ('work.tz', %(source_url)s, %(title)s, %(employer)s, %(location)s,
        %(application_url)s, %(facts_text)s, %(posting_text)s, %(content_hash)s)
ON CONFLICT (source_url) DO UPDATE SET
    title = EXCLUDED.title,
    employer = EXCLUDED.employer,
    location = EXCLUDED.location,
    application_url = EXCLUDED.application_url,
    facts_text = EXCLUDED.facts_text,
    posting_text = EXCLUDED.posting_text,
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
    if len(posting["posting_text"]) < 100:
        raise ValueError("Description is unexpectedly short")
    # Hash content, excluding crawl time, so repeated imports are stable.
    content = json.dumps(posting, sort_keys=True, ensure_ascii=False)
    posting["content_hash"] = hashlib.sha256(content.encode()).hexdigest()
    return posting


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
    parser.add_argument("command", choices=["init-db", "preview", "import"])
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.limit <= 10:
        parser.error("--limit must be between 1 and 10 for this learning adapter")
    load_dotenv()
    if args.command == "preview":
        for posting in scrape(args.limit):
            print(json.dumps(posting, ensure_ascii=False, indent=2))
        return
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        parser.error("Set DATABASE_URL in .env first")
    # All inserts commit together. A fetch/parse failure rolls this import back.
    with psycopg.connect(database_url) as connection:
        if args.command == "init-db":
            connection.execute(SCHEMA)
            print("Created source_postings table")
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
