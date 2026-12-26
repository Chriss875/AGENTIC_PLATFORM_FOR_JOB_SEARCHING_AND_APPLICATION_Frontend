"""Store organizations and their official recruiting sources in PostgreSQL."""

import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row


ROOT = Path(__file__).resolve().parent
COMPANY_CATALOGUE = ROOT / "company_sources.json"
LINKEDIN_CATALOGUE = ROOT / "company_linkedin.json"
CATEGORIES = ("company", "ngo", "government", "international")
SOURCE_KINDS = ("vacancy_listing", "group_portal", "careers_info", "official_channel")
SCHEMA = """
CREATE TABLE IF NOT EXISTS organizations (
    organization_key text PRIMARY KEY,
    name text NOT NULL CHECK (btrim(name) <> ''),
    category text NOT NULL CHECK (category IN ('company', 'ngo', 'government', 'international')),
    sector text,
    reference_url text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS organization_linkedin_pages (
    organization_key text PRIMARY KEY REFERENCES organizations (organization_key),
    page_url text NOT NULL,
    page_scope text NOT NULL CHECK (page_scope IN ('local', 'group')),
    evidence_url text NOT NULL,
    verified_on date NOT NULL
);
ALTER TABLE crawl_sources ADD COLUMN IF NOT EXISTS organization_key text
    REFERENCES organizations (organization_key);
ALTER TABLE crawl_sources ADD COLUMN IF NOT EXISTS source_kind text
    CHECK (source_kind IN ('vacancy_listing', 'group_portal', 'careers_info', 'official_channel'));
ALTER TABLE crawl_sources ADD COLUMN IF NOT EXISTS verification_url text;
CREATE INDEX IF NOT EXISTS crawl_sources_organization_idx
    ON crawl_sources (organization_key) WHERE organization_key IS NOT NULL;
"""


def initialize_registry(connection):
    connection.execute("SET LOCAL lock_timeout = '3s'")
    connection.execute(SCHEMA)


def https_url(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError(f"Expected a public HTTPS URL, got {url!r}")
    return url


def seed_registry(connection, catalogue):
    added_organizations = added_sources = 0
    for record in catalogue:
        key = record["key"]
        category = record["category"]
        if category not in CATEGORIES:
            raise ValueError(f"Unknown organization category for {key}: {category}")
        added_organizations += connection.execute(
            """INSERT INTO organizations (organization_key, name, category, sector, reference_url)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (organization_key) DO NOTHING""",
            (key, record["name"], category, record.get("sector"), https_url(record["reference_url"])),
        ).rowcount
        for source in record.get("sources", []):
            kind = source["kind"]
            if kind not in SOURCE_KINDS:
                raise ValueError(f"Unknown source kind for {key}: {kind}")
            added_sources += connection.execute(
                """INSERT INTO crawl_sources (
                       source_key, display_name, category, seed_url, adapter,
                       page_budget, enabled, organization_key, source_kind, verification_url
                   ) VALUES (%s, %s, %s, %s, %s, 1, false, %s, %s, %s)
                   ON CONFLICT (source_key) DO NOTHING""",
                (source["key"], record["name"], category, https_url(source["url"]),
                 source.get("adapter", "pending"), key, kind,
                 https_url(source.get("verification_url", source["url"]))),
            ).rowcount
    return added_organizations, added_sources


def list_registry(connection, category):
    return connection.execute(
        """SELECT o.name, o.category, o.sector, o.reference_url, s.source_key,
                  s.seed_url, s.source_kind, s.verification_url, s.adapter,
                  CASE
                      WHEN s.source_key IS NULL THEN 'needs_source'
                      WHEN s.adapter = 'pending' THEN 'needs_crawler_validation'
                      WHEN s.access_review_reason IS NOT NULL THEN 'access_review'
                      WHEN s.enabled THEN 'enabled'
                      ELSE 'disabled'
                  END AS status
           FROM organizations o
           LEFT JOIN crawl_sources s USING (organization_key)
           WHERE (%s::text IS NULL OR o.category = %s)
           ORDER BY o.category, o.sector, o.name, s.source_key""",
        (category, category),
    ).fetchall()


def seed_linkedin_pages(connection, catalogue, verified_on):
    added = 0
    for key, page in catalogue.items():
        slug = page["slug"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", slug, re.ASCII):
            raise ValueError(f"Invalid LinkedIn company page slug for {key}: {slug!r}")
        url = f"https://www.linkedin.com/company/{slug}/"
        added += connection.execute(
            """INSERT INTO organization_linkedin_pages
                   (organization_key, page_url, page_scope, evidence_url, verified_on)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (organization_key) DO UPDATE
               SET page_url=EXCLUDED.page_url, page_scope=EXCLUDED.page_scope,
                   evidence_url=EXCLUDED.evidence_url, verified_on=EXCLUDED.verified_on
               WHERE organization_linkedin_pages.verified_on <= EXCLUDED.verified_on
                   AND (organization_linkedin_pages.page_url, organization_linkedin_pages.page_scope,
                        organization_linkedin_pages.evidence_url, organization_linkedin_pages.verified_on)
                       IS DISTINCT FROM (EXCLUDED.page_url, EXCLUDED.page_scope,
                                         EXCLUDED.evidence_url, EXCLUDED.verified_on)""",
            (key, url, page["scope"], https_url(page.get("evidence_url", url)), verified_on),
        ).rowcount
    return added


def list_linkedin_pages(connection):
    return connection.execute(
        """SELECT o.name, o.organization_key, p.page_url, p.page_scope,
                  p.evidence_url, p.verified_on::text AS verified_on
           FROM organizations o
           LEFT JOIN organization_linkedin_pages p USING (organization_key)
           WHERE o.category = 'company'
           ORDER BY o.name"""
    ).fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    seed = commands.add_parser("seed", help="Add organizations and disabled source candidates")
    seed.add_argument("--catalogue", type=Path, default=COMPANY_CATALOGUE)
    listing = commands.add_parser("list", help="Show organizations and source readiness")
    listing.add_argument("--category", choices=CATEGORIES)
    linkedin_seed = commands.add_parser("linkedin-seed", help="Add verified company pages for reference")
    linkedin_seed.add_argument("--catalogue", type=Path, default=LINKEDIN_CATALOGUE)
    commands.add_parser("linkedin-list", help="Show verified LinkedIn pages and coverage gaps")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as connection:
        if args.command == "seed":
            catalogue = json.loads(args.catalogue.read_text(encoding="utf-8"))
            initialize_registry(connection)
            organizations, sources = seed_registry(connection, catalogue)
            print(f"Added {organizations} organizations and {sources} sources.")
        elif args.command == "linkedin-seed":
            catalogue = json.loads(args.catalogue.read_text(encoding="utf-8"))
            initialize_registry(connection)
            changed = seed_linkedin_pages(connection, catalogue["companies"], catalogue["verified_on"])
            print(f"Added or updated {changed} LinkedIn company pages.")
        elif args.command == "linkedin-list":
            print(json.dumps(list_linkedin_pages(connection), indent=2, ensure_ascii=False))
        else:
            print(json.dumps(list_registry(connection, args.category), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
