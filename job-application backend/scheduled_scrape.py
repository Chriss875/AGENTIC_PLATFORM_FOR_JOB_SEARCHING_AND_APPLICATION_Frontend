import argparse
import asyncio
from datetime import datetime
import json
import os
from pathlib import Path
import plistlib
import re
import sys
from urllib.parse import urlparse
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from company_careers import ADAPTER
from crawl_board import crawl_board
from official_careers import BAYER_ADAPTER, BROWSER_ADAPTERS, CITI_ADAPTER, DSE_ADAPTER, FEED_ADAPTERS, G4S_ADAPTER, MELIA_ADAPTER, MONITOR_ADAPTERS, NCBA_ADAPTER, SEARCH_ADAPTER, WATCH_ADAPTER
from scrape_sources import EAT, SOURCES, initialize_database, reconcile, run_source
from source_registry import initialize_registry


ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "instance" / "scraper"
HOURS = (3, 8, 16)
LABEL = "com.rafiki.job-board-ingestion"
COMPANY_LABEL = "com.rafiki.company-ingestion"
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
ALTER TABLE crawl_sources ADD COLUMN IF NOT EXISTS refresh_requested_at timestamptz;
ALTER TABLE crawl_runs ADD COLUMN IF NOT EXISTS run_kind text NOT NULL DEFAULT 'historical';
CREATE INDEX IF NOT EXISTS crawl_runs_kind_source_idx
    ON crawl_runs (source_key, run_kind, id DESC);
ALTER TABLE crawl_sources ADD COLUMN IF NOT EXISTS min_request_delay_seconds integer NOT NULL DEFAULT 2
    CHECK (min_request_delay_seconds >= 2);
ALTER TABLE crawl_sources ADD COLUMN IF NOT EXISTS retry_after_at timestamptz;
ALTER TABLE crawl_sources ADD COLUMN IF NOT EXISTS access_review_reason text;
CREATE OR REPLACE VIEW company_page_changes AS
SELECT r.id AS run_id, s.source_key, s.display_name, r.finished_at, r.report->'new_items' AS new_items, s.seed_url
FROM crawl_runs r JOIN crawl_sources s USING (source_key)
WHERE jsonb_array_length(COALESCE(r.report->'new_items', '[]'::jsonb)) > 0;
CREATE OR REPLACE VIEW crawl_source_health AS
SELECT s.source_key, s.display_name, s.enabled,
       s.refresh_requested_at, latest.started_at AS last_refresh_attempt_at,
       latest.status AS last_refresh_status,
       latest.report->>'coverage' AS last_refresh_coverage,
       latest.report->'errors' AS last_refresh_errors,
       success.finished_at AS last_successful_refresh_at,
       s.min_request_delay_seconds, s.retry_after_at, s.access_review_reason
FROM crawl_sources s
LEFT JOIN LATERAL (
    SELECT started_at, status, report FROM crawl_runs
    WHERE source_key = s.source_key AND run_kind = 'refresh'
    ORDER BY id DESC LIMIT 1
) latest ON true
LEFT JOIN LATERAL (
    SELECT finished_at FROM crawl_runs
    WHERE source_key = s.source_key AND run_kind = 'refresh' AND status = 'completed'
    ORDER BY finished_at DESC LIMIT 1
) success ON true;
"""


def initialize(database_url):
    initialize_database(database_url)
    with psycopg.connect(database_url) as connection:
        connection.execute(SCHEMA)
        initialize_registry(connection)
        with connection.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO crawl_sources
                   (source_key, display_name, category, page_budget, seed_url, adapter)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT (source_key) DO NOTHING""",
                [(*source, *SOURCES[source[0]]) for source in SOURCE_DEFAULTS],
            )


def refresh_requested(connection, key):
    return connection.execute(
        """SELECT COALESCE(refresh_requested_at > now() - interval '2 hours', false) AS pending
           FROM crawl_sources WHERE source_key = %s""", (key,),
    ).fetchone()["pending"]


async def run(database_url, keys=None, page_limit=None, engine="crawlee", *, kind="manual", retry_urls=None, company_refresh=False, pilot=False):
    if pilot and (kind != "manual" or engine != "crawlee" or len(keys or []) != 1):
        raise ValueError("A pilot requires exactly one registered Crawlee source")
    refresh = kind == "refresh"
    backfill = kind == "backfill"
    batch_key = 731432 if company_refresh else {"refresh": 731428, "backfill": 731429, "manual": 731430}[kind]
    with psycopg.connect(database_url, autocommit=True, row_factory=dict_row) as connection:
        if not connection.execute("SELECT pg_try_advisory_lock(%s) AS acquired", (batch_key,)).fetchone()["acquired"]:
            print(f"A {kind} batch is already running.", flush=True)
            return
        sources = connection.execute(
            """SELECT * FROM crawl_sources WHERE (enabled OR %(pilot)s) AND source_key <> 'zoom'
               AND (%(keys)s::text[] IS NULL OR source_key = ANY(%(keys)s::text[]))
               AND (NOT %(company_refresh)s OR category = 'company')
               AND (NOT %(board_refresh)s OR category <> 'company')
               ORDER BY source_key""", {"keys": keys, "pilot": pilot, "company_refresh": company_refresh,
                     "board_refresh": refresh and not company_refresh and keys is None},
        ).fetchall()
        if backfill and keys:
            order = {key: index for index, key in enumerate(keys)}
            sources.sort(key=lambda source: order[source["source_key"]])

        # An older runner may still hold the pre-migration global lock.
        while not connection.execute("SELECT pg_try_advisory_lock(731427) AS acquired").fetchone()["acquired"]:
            print("Waiting for the earlier scraper batch to release its lock.", flush=True)
            await asyncio.sleep(60)
        connection.execute("SELECT pg_advisory_unlock(731427)")

        source_keys = [source["source_key"] for source in sources]
        if refresh:
            connection.execute(
                "UPDATE crawl_sources SET refresh_requested_at = now() WHERE source_key = ANY(%s)",
                (source_keys,),
            )
        try:
            pending = list(sources)
            while pending:
                next_pass = []
                for source in pending:
                    key = source["source_key"]
                    if backfill and refresh_requested(connection, key):
                        next_pass.append(source)
                        continue
                    host = urlparse(source["seed_url"]).netloc.lower()
                    host_locked = connection.execute(
                        "SELECT pg_try_advisory_lock(731433, hashtext(%s)) AS acquired", (host,),
                    ).fetchone()["acquired"]
                    if not host_locked:
                        print(f"{key}: {kind} waiting for another run on {host}", flush=True)
                        next_pass.append(source)
                        continue
                    try:
                        locked = connection.execute(
                            "SELECT pg_try_advisory_lock(731431, hashtext(%s)) AS acquired", (key,),
                        ).fetchone()["acquired"]
                        if not locked:
                            print(f"{key}: {kind} waiting for the source lock", flush=True)
                            next_pass.append(source)
                            continue
                        try:
                            paused = await run_registered_source(
                                connection, database_url, source, kind, engine, page_limit, retry_urls
                            )
                            if paused:
                                next_pass.append(source)
                        finally:
                            if refresh:
                                connection.execute(
                                    "UPDATE crawl_sources SET refresh_requested_at = NULL WHERE source_key = %s",
                                    (key,),
                                )
                            connection.execute("SELECT pg_advisory_unlock(731431, hashtext(%s))", (key,))
                    finally:
                        connection.execute("SELECT pg_advisory_unlock(731433, hashtext(%s))", (host,))
                pending = next_pass
                if pending:
                    await asyncio.sleep(15)
        finally:
            if refresh:
                connection.execute(
                    "UPDATE crawl_sources SET refresh_requested_at = NULL WHERE source_key = ANY(%s)",
                    (source_keys,),
                )
        with psycopg.connect(database_url) as write_connection:
            print(f"Linked {reconcile(write_connection)} matching cross-posts", flush=True)


async def run_registered_source(connection, database_url, source, kind, engine, page_limit, retry_urls):
    key, adapter = source["source_key"], source["adapter"]
    policy = connection.execute(
        """SELECT access_review_reason,
                  (SELECT max(retry_after_at) FROM crawl_sources
                   WHERE split_part(lower(seed_url), '/', 3) = %s) AS retry_after_at
           FROM crawl_sources WHERE source_key = %s""",
        (urlparse(source["seed_url"]).netloc.lower(), key),
    ).fetchone()
    if policy["access_review_reason"]:
        print(f"{key}: held for access review ({policy['access_review_reason']})", flush=True)
        return False
    retry_after = policy["retry_after_at"]
    if retry_after and retry_after > datetime.now(EAT):
        print(f"{key}: waiting until {retry_after.isoformat()} per the source cooldown", flush=True)
        return False
    if kind == "backfill" and key == "ajiracotz":
        source = {**source, "seed_url": "https://ajira.co.tz/jobs/"}
    connection.execute(
        """UPDATE crawl_runs SET status = 'interrupted', finished_at = now()
           WHERE source_key = %s AND status = 'running'""", (key,),
    )
    previous = None
    refresh_urls = None
    budget = page_limit or source["page_budget"]
    is_api = adapter in {"cv", "ekazi", "portal", "kazi"} | FEED_ADAPTERS
    if kind == "refresh" and not is_api:
        refresh_urls = []
        if key in {"ajiracotz", "work.tz", "ajiraleo", "jobweb", "mabumbe"}:
            last_refresh = connection.execute(
                """SELECT report->'listing_urls' AS urls FROM crawl_runs
                   WHERE source_key = %s AND run_kind = 'refresh' AND status = 'completed'
                   ORDER BY finished_at DESC LIMIT 1""", (key,),
            ).fetchone()
            if last_refresh and last_refresh["urls"]:
                refresh_urls = last_refresh["urls"]
                budget = None
    if kind == "backfill":
        budget = None
        previous = connection.execute(
            """SELECT id, status, report FROM crawl_runs WHERE source_key = %s AND run_kind = 'backfill'
               ORDER BY id DESC LIMIT 1""", (key,),
        ).fetchone()
        if previous and (
            previous["status"] != "interrupted" or previous["report"].get("seed_url") != source["seed_url"]
        ):
            previous = None

    if previous:
        run_id = previous["id"]
        connection.execute("UPDATE crawl_runs SET status = 'running', finished_at = NULL WHERE id = %s", (run_id,))
    else:
        run_id = connection.execute(
            """INSERT INTO crawl_runs (source_key, run_kind, status, report)
               VALUES (%s, %s, 'running', %s) RETURNING id""",
            (key, kind, Jsonb({"seed_url": source["seed_url"]})),
        ).fetchone()["id"]

    try:
        adapters = ({adapter for _, adapter in SOURCES.values()} - {"microdata"}) | {
            ADAPTER, BAYER_ADAPTER, CITI_ADAPTER, DSE_ADAPTER, G4S_ADAPTER, MELIA_ADAPTER, NCBA_ADAPTER, SEARCH_ADAPTER, WATCH_ADAPTER, *FEED_ADAPTERS,
            *MONITOR_ADAPTERS, *BROWSER_ADAPTERS,
        }
        if adapter not in adapters:
            raise ValueError("No supported adapter is configured")
        if engine == "legacy":
            report = run_source(
                key, database_url, budget, source_config=(source["seed_url"], adapter),
                minimum_delay=source["min_request_delay_seconds"],
            )
            report["engine"] = "legacy"
        else:
            old_report = previous["report"] if previous and "pages" in previous["report"] else None
            def save_progress(progress):
                connection.execute(
                    "UPDATE crawl_runs SET report = %s WHERE id = %s",
                    (Jsonb({**progress, "seed_url": source["seed_url"]}), run_id),
                )

            storage = "company-crawlee" if source["category"] == "company" and kind != "backfill" else "crawlee"
            report = await crawl_board(
                source, database_url, budget, LOG_DIR / storage, run_id,
                refresh_urls=refresh_urls,
                retry_urls=retry_urls,
                resume_report=old_report,
                save_progress=save_progress if kind == "backfill" else None,
                should_pause=(lambda: refresh_requested(connection, key)) if kind == "backfill" else None,
            )
        if report["coverage"] == "paused for scheduled refresh":
            status = "interrupted"
        elif report["errors"] or report["coverage"] == "incomplete":
            status = "partial" if report["pages"] else "failed"
        else:
            status = "completed"
    except OSError as error:
        status = "interrupted" if kind == "backfill" else "failed"
        report = connection.execute("SELECT report FROM crawl_runs WHERE id = %s", (run_id,)).fetchone()["report"]
        report["coverage"] = "incomplete"
        report["last_os_error"] = {
            "type": type(error).__name__,
            "errno": error.errno,
            "message": error.strerror or str(error),
        }
    except Exception as error:
        status = "failed"
        report = {"errors": [type(error).__name__]}
    if access_policy := report.get("access_policy"):
        if access_policy.get("review_required"):
            connection.execute(
                "UPDATE crawl_sources SET access_review_reason = %s WHERE source_key = %s",
                (access_policy["reason"], key),
            )
        elif access_policy.get("retry_at"):
            connection.execute(
                """UPDATE crawl_sources SET retry_after_at = GREATEST(retry_after_at, %s::timestamptz)
                   WHERE source_key = %s""",
                (access_policy["retry_at"], key),
            )
            if kind == "backfill":
                status = "interrupted"
    report["seed_url"] = source["seed_url"]
    connection.execute(
        """UPDATE crawl_runs SET finished_at = now(), status = %s, report = %s
           WHERE id = %s""", (status, Jsonb(report), run_id),
    )
    log_report = {field: value for field, value in report.items() if field not in {"listing_urls", "listing_keys", "page_items"}}
    print(json.dumps({"run_id": run_id, "source": key, "kind": kind, "status": status, **log_report}), flush=True)
    return report.get("coverage") == "paused for scheduled refresh"


def failed_detail_urls(database_url, run_id):
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        row = connection.execute(
            "SELECT source_key, report FROM crawl_runs WHERE id = %s AND status = 'partial'",
            (run_id,),
        ).fetchone()
    if not row:
        raise ValueError("Retry needs the ID of a partially completed run")
    errors = row["report"].get("errors", ())
    if row["report"].get("access_policy") or any(
        re.search(r"HTTPError: (?:401|403|429)\b|access challenge", error, re.I) for error in errors
    ):
        raise ValueError("Source access was blocked or throttled. Review its access status before another run.")
    links = set()
    for error in errors:
        # Older reports store error messages as strings. Retry only known detail
        # routes and transient HTTP/server or network errors.
        link, separator, message = error.partition(": ")
        if not separator:
            continue
        if not re.match(r"HTTPError: (?:500|502|504)\b|(?:ConnectionError|ReadTimeout|ConnectTimeout):", message):
            continue
        path = urlparse(link).path
        if re.fullmatch(r"/(?:en/)?jobs?/[^/]+/?", path):
            links.add(link)
    return row["source_key"], sorted(links)


def schedule(*, companies=False):
    command = "company-scheduled" if companies else "scheduled"
    log_name = "company-scheduled" if companies else "scheduled"
    return {
        "Label": COMPANY_LABEL if companies else LABEL,
        "ProgramArguments": [str(ROOT / ".venv" / "bin" / "python"), "-u",
                             str(ROOT / "scheduled_scrape.py"), command],
        "WorkingDirectory": str(ROOT),
        "StartCalendarInterval": [{"Hour": hour, "Minute": 0} for hour in ((3,) if companies else HOURS)],
        "StandardOutPath": str(LOG_DIR / f"{log_name}.log"),
        "StandardErrorPath": str(LOG_DIR / f"{log_name}-errors.log"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "run", "backfill", "scheduled", "plist", "company-scheduled", "company-plist"))
    parser.add_argument("--sources", nargs="+")
    parser.add_argument("--pilot-source", help="Run one registered source without enabling it")
    parser.add_argument("--retry-run", type=int, help="Retry transient detail errors from a partial run")
    parser.add_argument("--max-pages", type=int, choices=range(1, 101))
    parser.add_argument("--engine", choices=("crawlee", "legacy"), default="crawlee",
                        help="Choose the queue runner for a manual troubleshooting run")
    args = parser.parse_args()
    if args.pilot_source and (args.command != "run" or args.sources or args.retry_run is not None
                              or args.engine != "crawlee"):
        parser.error("--pilot-source requires a manual Crawlee run without --sources or --retry-run")
    if args.retry_run is not None and (args.command != "run" or args.sources or args.engine != "crawlee"):
        parser.error("--retry-run requires a manual Crawlee run without --sources")
    if args.engine == "legacy" and args.command != "run":
        parser.error("--engine legacy is available only for manual runs")
    if args.command == "backfill" and args.max_pages is not None:
        parser.error("A backfill follows all available pages")
    if args.command in {"plist", "company-plist"}:
        sys.stdout.buffer.write(plistlib.dumps(schedule(companies=args.command == "company-plist")))
        return
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    load_dotenv(ROOT / ".env")
    database_url = os.environ["DATABASE_URL"]
    if args.command == "init":
        initialize(database_url)
        return
    print(f"Starting job-board update at {datetime.now(EAT).isoformat()}", flush=True)
    kind = {"scheduled": "refresh", "company-scheduled": "refresh", "backfill": "backfill", "run": "manual"}[args.command]
    retry_urls = None
    if args.retry_run is not None:
        try:
            key, retry_urls = failed_detail_urls(database_url, args.retry_run)
        except ValueError as error:
            parser.error(str(error))
        args.sources = [key]
        if not retry_urls:
            print("No detail URLs with eligible transient errors were recorded.")
            return
    asyncio.run(run(
        database_url, [args.pilot_source] if args.pilot_source else args.sources, args.max_pages, args.engine,
        kind=kind, retry_urls=retry_urls, company_refresh=args.command == "company-scheduled",
        pilot=bool(args.pilot_source),
    ))


if __name__ == "__main__":
    main()
