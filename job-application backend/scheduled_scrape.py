import argparse
import asyncio
from datetime import datetime
import json
import os
from pathlib import Path
import plistlib
import sys
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from crawl_board import crawl_board
from scrape_sources import EAT, SOURCES, initialize_database, reconcile, run_source


ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "instance" / "scraper"
HOURS = (3, 8, 16)
LABEL = "com.rafiki.job-board-ingestion"
SOURCE_DEFAULTS = (
    ("ajiracotz", "Ajira.co.tz", "job_board", 8),
    ("mabumbe", "Mabumbe", "job_board", 3),
    ("work.tz", "Work.tz", "job_board", 3),
    ("ajiramarket", "Ajira Market", "job_board", 3),
    ("ajiraportal", "Ajira Portal", "government", 1),
    ("ajiraleo", "AjiraLeo", "job_board", 3),
    ("jobweb", "Jobweb Tanzania", "job_board", 1),
    ("cvpeople", "CVPeople Africa", "job_board", 1),
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS crawl_sources (
    source_key text PRIMARY KEY,
    display_name text NOT NULL,
    category text NOT NULL CHECK (category IN ('job_board','company','government','ngo','international')),
    seed_url text NOT NULL,
    adapter text NOT NULL,
    page_budget integer NOT NULL CHECK (page_budget BETWEEN 1 AND 100),
    enabled boolean NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS crawl_runs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_key text NOT NULL REFERENCES crawl_sources(source_key),
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    status text NOT NULL CHECK (status IN ('running','completed','partial','failed','interrupted')),
    report jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS crawl_runs_source_started_idx
    ON crawl_runs (source_key, started_at DESC);
"""


def initialize(database_url):
    initialize_database(database_url)
    with psycopg.connect(database_url) as connection:
        connection.execute(SCHEMA)
        with connection.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO crawl_sources
                   (source_key, display_name, category, page_budget, seed_url, adapter)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT (source_key) DO NOTHING""",
                [(*source, *SOURCES[source[0]]) for source in SOURCE_DEFAULTS],
            )


async def run(database_url, keys=None, page_limit=None, engine="crawlee", *, backfill=False):
    with psycopg.connect(database_url, autocommit=True, row_factory=dict_row) as connection:
        if not connection.execute("SELECT pg_try_advisory_lock(731427) AS acquired").fetchone()["acquired"]:
            print("Another scheduled batch is running.", flush=True)
            return
        connection.execute(
            """UPDATE crawl_runs SET status = 'interrupted', finished_at = now()
               WHERE status = 'running'"""
        )
        sources = connection.execute(
            """SELECT * FROM crawl_sources WHERE enabled
               AND (%(keys)s::text[] IS NULL OR source_key = ANY(%(keys)s::text[]))
               ORDER BY source_key""",
            {"keys": keys},
        ).fetchall()
        if backfill and keys:
            order = {key: index for index, key in enumerate(keys)}
            sources.sort(key=lambda source: order[source["source_key"]])
        adapters = {adapter for _, adapter in SOURCES.values()} - {"microdata"}
        for source in sources:
            key = source["source_key"]
            if key == "zoom":
                continue
            run_id = connection.execute(
                "INSERT INTO crawl_runs (source_key, status) VALUES (%s, 'running') RETURNING id",
                (key,),
            ).fetchone()["id"]
            try:
                if source["adapter"] not in adapters:
                    raise ValueError("No supported adapter is configured")
                budget = None if backfill else page_limit or source["page_budget"]
                if backfill and key == "ajiracotz":
                    source = {**source, "seed_url": "https://ajira.co.tz/jobs/"}
                is_api = source["adapter"] in {"cv", "ekazi", "portal", "kazi"}
                if (is_api and not backfill) or engine == "legacy":
                    report = run_source(
                        key, database_url, budget,
                        source_config=(source["seed_url"], source["adapter"]),
                    )
                    report["engine"] = "api" if is_api else "legacy"
                else:
                    report = await crawl_board(
                        source, database_url, budget, LOG_DIR / "crawlee", run_id
                    )
                coverage = report["coverage"]
                status = "failed" if report["errors"] and not report["pages"] else (
                    "partial" if report["errors"] else "completed"
                )
                if coverage == "incomplete":
                    status = "partial" if report["pages"] else "failed"
            except Exception as error:
                status = "failed"
                report = {"errors": [type(error).__name__]}
            connection.execute(
                """UPDATE crawl_runs SET finished_at = now(), status = %s, report = %s
                   WHERE id = %s""",
                (status, Jsonb(report), run_id),
            )
            print(json.dumps({"run_id": run_id, "source": key, "status": status, **report}), flush=True)
        with psycopg.connect(database_url) as write_connection:
            print(f"Linked {reconcile(write_connection)} matching cross-posts", flush=True)


def schedule():
    return {
        "Label": LABEL,
        "ProgramArguments": [str(ROOT / ".venv" / "bin" / "python"), "-u",
                             str(ROOT / "scheduled_scrape.py"), "scheduled"],
        "WorkingDirectory": str(ROOT),
        "StartCalendarInterval": [{"Hour": hour, "Minute": 0} for hour in HOURS],
        "StandardOutPath": str(LOG_DIR / "scheduled.log"),
        "StandardErrorPath": str(LOG_DIR / "scheduled-errors.log"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "run", "backfill", "scheduled", "plist"))
    parser.add_argument("--sources", nargs="+")
    parser.add_argument("--max-pages", type=int, choices=range(1, 101))
    parser.add_argument("--engine", choices=("crawlee", "legacy"), default="crawlee",
                        help="Choose the queue runner for a manual troubleshooting run")
    args = parser.parse_args()
    if args.engine == "legacy" and args.command != "run":
        parser.error("--engine legacy is available only for manual runs")
    if args.command == "backfill" and args.max_pages is not None:
        parser.error("A backfill follows all available pages")
    if args.command == "plist":
        sys.stdout.buffer.write(plistlib.dumps(schedule()))
        return
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    load_dotenv(ROOT / ".env")
    database_url = os.environ["DATABASE_URL"]
    if args.command == "init":
        initialize(database_url)
        return
    print(f"Starting job-board update at {datetime.now(EAT).isoformat()}", flush=True)
    asyncio.run(run(database_url, args.sources, args.max_pages, args.engine, backfill=args.command in {"backfill", "scheduled"}))


if __name__ == "__main__":
    main()
