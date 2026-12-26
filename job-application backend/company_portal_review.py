"""Record external recruiting links and check their public access before activation."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
import requests

from scrape_sources import Client

ROOT = Path(__file__).resolve().parent
PROVIDERS = {
    "bamboohr.com": "BambooHR",
    "csod.com": "Cornerstone",
    "erecruit.co": "eRecruit",
    "myworkdayjobs.com": "Workday",
    "oraclecloud.com": "Oracle Recruiting",
    "pinpointhq.com": "Pinpoint",
    "smartrecruiters.com": "SmartRecruiters",
    "talent-soft.com": "Talentsoft",
    "yello.co": "Yello",
    "zohorecruit.in": "Zoho Recruit",
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS company_portal_reviews (
    source_key text NOT NULL REFERENCES crawl_sources (source_key),
    portal_url text NOT NULL,
    publisher_url text NOT NULL,
    provider text,
    status text NOT NULL DEFAULT 'linked',
    checked_at timestamptz,
    findings jsonb NOT NULL DEFAULT '{}'::jsonb,
    PRIMARY KEY (source_key, portal_url)
);
"""


def recruitment_target(candidate):
    try:
        target = urlsplit(candidate)
        if target.scheme != "https" or not target.hostname or target.username is not None or target.password is not None:
            return None
        if target.port not in (None, 443):
            return None
    except ValueError:
        return None
    host = target.hostname.lower()
    for domain, provider in PROVIDERS.items():
        if host == domain or host.endswith("." + domain):
            return target._replace(netloc=host, fragment="").geturl(), provider
    return None


def initialize_reviews(connection):
    connection.execute(SCHEMA)


def record_links(connection):
    rows = connection.execute(
        """SELECT s.source_key, COALESCE(a.findings->>'audited_url', s.seed_url) AS publisher_url,
                  a.findings->'linked_portals' AS candidates
           FROM company_source_audits a JOIN crawl_sources s USING (source_key)
           WHERE s.category = 'company' AND a.findings ? 'linked_portals'"""
    ).fetchall()
    added = 0
    for row in rows:
        seen = set()
        for candidate in row["candidates"]:
            target = recruitment_target(candidate)
            if target is None:
                continue
            url, provider = target
            parsed = urlsplit(url)
            comparison = (parsed.hostname, parsed.path.rstrip("/"), parsed.query)
            if comparison in seen or parsed.hostname == urlsplit(row["publisher_url"]).hostname:
                continue
            seen.add(comparison)
            added += connection.execute(
                """INSERT INTO company_portal_reviews (source_key,portal_url,publisher_url,provider)
                   VALUES (%s,%s,%s,%s) ON CONFLICT (source_key,portal_url) DO NOTHING""",
                (row["source_key"], url, row["publisher_url"], provider),
            ).rowcount
    return added


def probe_portal(row):
    try:
        client = Client(row["portal_url"], row["min_request_delay_seconds"])
        with client.session:
            response = client.get(row["portal_url"])
    except requests.HTTPError as error:
        code = error.response.status_code if error.response is not None else None
        if code in {401, 403, 429}:
            status = "access_review"
        else:
            status = "fetch_error"
        return status, {"http_status": code}
    except (requests.RequestException, ValueError) as error:
        reason = str(error)[:230]
        if "Off-source redirect" in reason:
            status = "redirect_review"
        elif any(marker in reason.lower() for marker in ("robots", "access challenge")):
            status = "access_review"
        else:
            status = "fetch_error"
        return status, {"reason": reason}

    page = BeautifulSoup(response.text, "html.parser")
    for node in page.select("script,style,noscript,template"):
        node.decompose()
    visible = bool(page.get_text(" ", strip=True))
    return ("parser_review" if visible else "client_rendered"), {
        "http_status": response.status_code,
        "public_text": visible,
        "title": page.title.get_text(" ", strip=True)[:150] if page.title else "",
    }


def save_review(connection, source_key, url, status, findings):
    connection.execute(
        """UPDATE company_portal_reviews SET status=%s, checked_at=now(), findings=%s
           WHERE source_key=%s AND portal_url=%s""",
        (status, Jsonb(findings), source_key, url),
    )


def review_new_portals(database_url):
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        rows = connection.execute(
            """SELECT p.source_key,p.portal_url,s.min_request_delay_seconds
               FROM company_portal_reviews p JOIN crawl_sources s USING (source_key)
               WHERE p.status='linked' ORDER BY p.source_key,p.portal_url"""
        ).fetchall()
    hosts = defaultdict(list)
    for row in rows:
        hosts[urlsplit(row["portal_url"]).hostname].append(row)

    def probe_host(group):
        with psycopg.connect(database_url, autocommit=True) as connection:
            reviewed = {}
            for row in group:
                url = row["portal_url"]
                if url not in reviewed:
                    reviewed[url] = probe_portal(row)
                status, findings = reviewed[url]
                save_review(connection, row["source_key"], url, status, findings)
                print(json.dumps({"source": row["source_key"], "portal": url, "status": status, **findings}), flush=True)
                if findings.get("http_status") in {401, 403, 429}:
                    break

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(probe_host, hosts.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("discover", "probe", "list"))
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    url = os.environ["DATABASE_URL"]
    with psycopg.connect(url, row_factory=dict_row) as db:
        initialize_reviews(db)
        if args.command == "discover":
            print(f"Recorded {record_links(db)} newly linked recruiting portals.")
        elif args.command == "list":
            rows = db.execute(
                """SELECT source_key,portal_url,publisher_url,provider,status,findings
                   FROM company_portal_reviews ORDER BY source_key,portal_url"""
            ).fetchall()
            print(json.dumps(rows, indent=2, ensure_ascii=False))
    if args.command == "probe":
        review_new_portals(url)


if __name__ == "__main__":
    main()
