"""Audit public company recruiting sources without importing live postings."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
import requests

from scrape_sources import Client, json_nodes


ROOT = Path(__file__).resolve().parent
SCHEMA = """
CREATE TABLE IF NOT EXISTS company_source_audits (
    source_key text PRIMARY KEY REFERENCES crawl_sources (source_key),
    checked_at timestamptz NOT NULL DEFAULT now(),
    status text NOT NULL,
    findings jsonb NOT NULL
);
"""
QUERY = """
SELECT o.name, o.organization_key, s.source_key, s.seed_url, s.source_kind,
       s.adapter, s.enabled, s.min_request_delay_seconds
FROM organizations o
LEFT JOIN crawl_sources s USING (organization_key)
WHERE o.category = 'company'
ORDER BY o.organization_key, s.source_key
"""
JOB_PATH = re.compile(r"/(?:jobs?|vacanc(?:y|ies)|positions?|opportunit(?:y|ies)|job-detail|view-advert|recruitment)/[^/]+", re.I)
EMPTY = re.compile(r"\bno (?:current |open |matching )?(?:jobs|vacancies|positions|results)\b", re.I)


def inspect(source):
    url = source["seed_url"]
    host = urlsplit(url).hostname or ""
    if host == "linkedin.com" or host.endswith(".linkedin.com"):
        return {"status": "reference_only", "reason": "LinkedIn company reference"}
    try:
        client = Client(url, source["min_request_delay_seconds"])
        with client.session:
            response = client.get(url)
    except requests.HTTPError as error:
        code = error.response.status_code if error.response is not None else None
        result = "access_blocked" if code in {401, 403, 429} else "http_error"
        return {"status": result, "http_status": code}
    except (requests.RequestException, ValueError) as error:
        reason = str(error)[:250]
        result = "fetch_error"
        if re.search(r"robots|access challenge|disallowed", reason, re.I):
            result = "access_review"
        if "Off-source redirect" in reason:
            result = "redirect_review"
        return {"status": result, "reason": reason}

    soup = BeautifulSoup(response.text, "html.parser")
    posting_count = 0
    for element in soup.select('script[type="application/ld+json"]'):
        try:
            for node in json_nodes(json.loads(element.get_text())):
                kind = node.get("@type")
                posting_count += kind == "JobPosting" or isinstance(kind, list) and "JobPosting" in kind
        except (TypeError, ValueError):
            continue
    candidates = set()
    offsite = set()
    for anchor in soup.select("a[href]"):
        link = urlsplit(urljoin(url, anchor["href"]))
        if link.scheme != "https" or not link.hostname:
            continue
        if link.hostname != host:
            if re.search(r"\b(?:careers|vacancies|search jobs|job openings|view jobs)\b",
                         anchor.get_text(" ", strip=True), re.I):
                offsite.add(link._replace(query="", fragment="").geturl())
            continue
        if JOB_PATH.search(link.path) and link.path.rstrip("/") != urlsplit(url).path.rstrip("/"):
            candidates.add(link._replace(fragment="").geturl())
    headline = soup.title.get_text(" ", strip=True)[:160] if soup.title else ""
    if source["enabled"] and source["adapter"] != "pending":
        status = "adapter_configured"
    elif not response.content.strip() or (not headline and not soup.get_text(" ", strip=True)):
        status = "empty_response"
    elif posting_count or candidates:
        status = "listing_candidates"
    elif EMPTY.search(soup.get_text(" ", strip=True)):
        status = "explicit_empty_listing"
    elif offsite:
        status = "linked_portal_review"
    else:
        status = "parser_or_feed_needed"
    return {
        "status": status, "http_status": response.status_code, "title": headline,
        "structured_postings": posting_count, "candidate_count": len(candidates),
        "example_links": sorted(candidates)[:4], "linked_portals": sorted(offsite)[:4],
    }


def audit(database_url):
    with psycopg.connect(database_url, row_factory=dict_row) as db:
        db.execute(SCHEMA)
        sources = db.execute(QUERY).fetchall()
    by_host = defaultdict(list)
    for source in sources:
        if source["source_key"]:
            by_host[urlsplit(source["seed_url"]).hostname].append(source)
        else:
            print(json.dumps({"company": source["name"], "status": "no_registered_source"}), flush=True)

    def check_host(group):
        with psycopg.connect(database_url, autocommit=True) as db:
            for source in group:
                result = {"audited_url": source["seed_url"], **inspect(source)}
                db.execute(
                    """INSERT INTO company_source_audits (source_key,status,findings)
                       VALUES (%s,%s,%s)
                       ON CONFLICT (source_key) DO UPDATE SET checked_at=now(),
                           status=EXCLUDED.status, findings=EXCLUDED.findings""",
                    (source["source_key"], result["status"], Jsonb(result)),
                )
                print(json.dumps({"company": source["name"], "source": source["source_key"], **result}), flush=True)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(check_host, by_host.values()))


if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    audit(os.environ["DATABASE_URL"])
