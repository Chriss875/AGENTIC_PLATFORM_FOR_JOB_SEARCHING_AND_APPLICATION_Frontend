import asyncio
from datetime import timedelta
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from crawlee import ConcurrencySettings, Request
from crawlee.configuration import Configuration
from crawlee.crawlers import BasicCrawler
from crawlee.events import LocalEventManager
from crawlee.storage_clients import FileSystemStorageClient
from crawlee.statistics import Statistics
from crawlee.storages import RequestQueue
import psycopg
import requests
from browser_pages import BrowserReader
from company_careers import ADAPTER, successfactors_detail, successfactors_links
from official_careers import (
    ATCL_ADAPTER, BAYER_ADAPTER, BROWSER_ADAPTERS, CITI_ADAPTER, CORNERSTONE_ADAPTER, DSE_ADAPTER, FEED_ADAPTERS, G4S_ADAPTER, MELIA_ADAPTER, MONITOR_ADAPTERS, NCBA_ADAPTER, ORACLE_ADAPTER, PERSEUS_ADAPTER, SEARCH_ADAPTER,
    TPC_ADAPTER, WATCH_ADAPTER, WORKABLE_ADAPTER, WORKDAY_ADAPTER, added_items, atcl_detail, atcl_links, bayer_links,
    cornerstone_postings, dse_detail, dse_links, monitor_items, monitored_postings,
    ncba_detail, ncba_links, oracle_postings, perseus_postings, search_links, street_address_detail, tpc_postings, watch_links,
    talentbrew_links, workable_postings, workday_postings,
)
from scrape_sources import Client, access_failure, api_postings, listing_links, new_report, next_page, parse_detail, persist_posting


async def crawl_board(source, database_url, page_budget, storage_dir, run_id, *,
                      refresh_urls=None, resume_report=None, should_pause=None, save_progress=None, retry_urls=None):
    name, seed, mode = source["source_key"], source["seed_url"], source["adapter"]
    report = resume_report if resume_report is not None else new_report(name)
    report.update(engine="crawlee", coverage="complete")
    previous_policy = report.pop("access_policy", None)
    if previous_policy and previous_policy.get("retry_at") and report["errors"]:
        report["errors"].pop()
    recently_seen = set(refresh_urls or ())
    observed_urls = set()
    overlap_pages = 0
    paused = False
    try:
        client = await asyncio.to_thread(Client, seed, source.get("min_request_delay_seconds", 2))
    except (ValueError, requests.RequestException) as error:
        if policy := access_failure(error):
            report["access_policy"] = policy
            if policy.get("retry_at"):
                report["listing_keys"] = (resume_report or {}).get("listing_keys", [])
        report["errors"].append(str(error)[:350])
        report["coverage"] = "incomplete"
        return report

    def allowed(url):
        address = urlparse(url)
        return address.scheme == "https" and address.netloc == client.host and client.robots.can_fetch(
            client.session.headers["User-Agent"], url
        )

    browser = BrowserReader(client)

    async def fetch(url):
        return await browser.read(url) if mode in BROWSER_ADAPTERS else await asyncio.to_thread(client.get, url)

    report["request_delay_seconds"] = client.delay
    config = Configuration(storage_dir=str(storage_dir), purge_on_start=False)
    storage = FileSystemStorageClient()
    queue = await RequestQueue.open(name=f"board-{run_id}", configuration=config, storage_client=storage)
    crawler = BasicCrawler(
        request_manager=queue,
        configuration=config,
        storage_client=storage,
        event_manager=LocalEventManager(),
        id=run_id,
        concurrency_settings=ConcurrencySettings(
            min_concurrency=1, max_concurrency=1, desired_concurrency=1,
            max_tasks_per_minute=60 / client.delay,
        ),
        max_request_retries=0,  # Client already retries transient errors at the source's crawl delay.
        use_session_pool=False,
        retry_on_blocked=False,
        request_handler_timeout=timedelta(minutes=10),
        statistics=Statistics.with_default_state(statistics_log_format="inline") if save_progress is None else None,
        statistics_log_format="inline",
    )
    expired_links = set()
    listing_keys = set(report.pop("listing_keys", ()))
    report.setdefault("blocked_details", 0)

    def yield_to_refresh():
        nonlocal paused
        if should_pause and should_pause():
            paused = True
            crawler.stop("A scheduled refresh is waiting for this source")

    def checkpoint():
        if save_progress:
            save_progress({**report, "listing_keys": sorted(listing_keys)})

    @crawler.failed_request_handler
    async def failed(context, error):
        report["errors"].append(f"{context.request.url}: {type(error).__name__}: {error}"[:350])
        policy = access_failure(error)
        if policy:
            report["access_policy"] = policy
            if policy.get("retry_at") and should_pause is not None:
                # Keep the throttled URL pending for a later invocation of this backfill.
                await queue.add_request(Request.from_url(
                    context.request.url, label=context.request.label, always_enqueue=True
                ))
                report["listing_keys"] = sorted(listing_keys - {context.request.unique_key})
            crawler.stop("Source asked the crawler to stop or slow down")
        elif isinstance(error, psycopg.Error):
            crawler.stop("Database write failed")


    try:
        with psycopg.connect(database_url, autocommit=True) as connection:
            @crawler.router.handler("listing")
            async def discover(context):
                nonlocal overlap_pages
                url = context.request.url
                if mode in {"cv", "portal", "kazi", "ekazi"} | FEED_ADAPTERS:
                    def import_feed():
                        if mode == WORKDAY_ADAPTER:
                            feed = workday_postings(client, url, source["display_name"], report)
                        elif mode == ORACLE_ADAPTER:
                            feed = oracle_postings(client, url, source["display_name"], report)
                        elif mode == TPC_ADAPTER:
                            feed = tpc_postings(client, url, source["display_name"], report)
                        elif mode == PERSEUS_ADAPTER:
                            feed = perseus_postings(client, url, source["display_name"], report)
                        elif mode == WORKABLE_ADAPTER:
                            feed = workable_postings(client, url, source["display_name"], report)
                        else:
                            feed = api_postings(client, url, mode, page_budget or 0, report)
                        for posting in feed:
                            persist_posting(connection, name, posting, report)
                    await asyncio.to_thread(import_feed)
                    return

                if mode == CORNERSTONE_ADAPTER:
                    rendered = await browser.read(url, capture="/rec-job-search/external/jobs")
                    for posting in cornerstone_postings(rendered.data, url, source["display_name"], report):
                        await asyncio.to_thread(persist_posting, connection, name, posting, report)
                    return

                response = await fetch(url)
                listing_keys.add(context.request.unique_key)
                if mode in MONITOR_ADAPTERS:
                    report["page_items"] = monitor_items(response.text, url, mode)
                    report["pages"] += 1
                    for posting in monitored_postings(response.text, url, source["display_name"]):
                        if allowed(posting["source_url"]):
                            report["discovered"] += 1
                            persist_posting(connection, name, posting, report)
                    previous = connection.execute(
                        """SELECT report->'page_items' FROM crawl_runs
                           WHERE source_key = %s AND status = 'completed' AND report->>'seed_url' = %s
                             AND report ? 'page_items' ORDER BY id DESC LIMIT 1""", (name, seed),
                    ).fetchone()
                    report["new_items"] = added_items(report["page_items"], previous[0])[:50] if previous else []
                    print(f"{name}: {len(report['new_items'])} new items", flush=True)
                    return
                soup = BeautifulSoup(response.text, "html.parser")
                if mode in {ADAPTER, MELIA_ADAPTER}:
                    links = successfactors_links(soup, url)
                elif mode == SEARCH_ADAPTER:
                    links = search_links(soup, url)
                elif mode == DSE_ADAPTER:
                    links = dse_links(soup, url)
                elif mode in {CITI_ADAPTER, G4S_ADAPTER}:
                    location = "Dar es Salaam" if mode == CITI_ADAPTER else "Tanzania"
                    links = talentbrew_links(soup, url, location)
                elif mode == BAYER_ADAPTER:
                    links = bayer_links(response.text, url)
                elif mode == ATCL_ADAPTER:
                    links = atcl_links(soup, url)
                elif mode == NCBA_ADAPTER:
                    links = ncba_links(soup, url)
                elif mode == WATCH_ADAPTER:
                    links = watch_links(soup, url)
                else:
                    links = listing_links(soup, url, client, mode, expired_links, report)
                report["pages"] += 1
                same_host_links = {link for link in links if urlparse(link).netloc == client.host}
                if refresh_urls is not None:
                    observed_urls.update(same_host_links)
                    known_page = bool(same_host_links) and same_host_links <= recently_seen
                    overlap_pages = overlap_pages + 1 if known_page else 0
                details = []
                for link in links:
                    if link in expired_links:
                        continue
                    if allowed(link):
                        details.append(Request.from_url(link, label="detail"))
                    elif urlparse(link).netloc == client.host:
                        report["blocked_details"] += 1
                upcoming = next_page(soup, url)
                if upcoming:
                    next_request = Request.from_url(upcoming, label="listing")
                    if next_request.unique_key in listing_keys:
                        report["errors"].append("Listing pagination repeated a page")
                    elif not allowed(upcoming):
                        report["errors"].append("Next listing page is outside the allowed source or disallowed by robots.txt")
                    elif overlap_pages >= 2:
                        report["coverage"] = "recent listing overlap reached"
                    elif page_budget is None or report["pages"] < page_budget:
                        details.append(next_request)
                    else:
                        report["coverage"] = "page limit reached"
                print(f"{name}: listing page {report['pages']}, {len(links)} candidate links", flush=True)
                await context.add_requests(details)
                checkpoint()
                yield_to_refresh()

            @crawler.router.handler("detail")
            async def extract(context):
                url = context.request.url
                report["discovered"] += 1
                response = await fetch(url)
                if mode in {ADAPTER, ATCL_ADAPTER, DSE_ADAPTER, MELIA_ADAPTER, NCBA_ADAPTER, SEARCH_ADAPTER}:
                    link = url
                    if mode == DSE_ADAPTER:
                        posting = dse_detail(response.text, url)
                    elif mode == ATCL_ADAPTER:
                        posting = atcl_detail(response.text, url, source["display_name"])
                    elif mode == NCBA_ADAPTER:
                        posting = ncba_detail(response.text, url, source["display_name"])
                    elif mode in {MELIA_ADAPTER, SEARCH_ADAPTER}:
                        posting = street_address_detail(response.text, url, source["display_name"])
                    else:
                        posting = successfactors_detail(response.text, url, source["display_name"])
                    if posting is None:
                        report["unparsed_or_nonjob"] += 1
                else:
                    link, posting = parse_detail(response, url, mode, report)
                if posting:
                    if mode == BAYER_ADAPTER:
                        posting["application_url"] = link
                    posting["source_url"] = link
                    persist_posting(connection, name, posting, report)
                if report["discovered"] % 10 == 0:
                    checkpoint()
                yield_to_refresh()

            requests_to_run = [Request.from_url(seed, label="listing")]
            if retry_urls is not None:
                requests_to_run = [Request.from_url(url, label="detail") for url in retry_urls if allowed(url)]
                if len(requests_to_run) != len(retry_urls):
                    report["errors"].append("Some queued retries are disallowed by source policy")
                report["coverage"] = "failed detail URLs rechecked"
            if requests_to_run:
                await crawler.run(requests_to_run, purge_request_queue=False)
    finally:
        await browser.close()
        client.session.close()
    if refresh_urls is not None:
        report["listing_urls"] = sorted(observed_urls)
    if paused:
        report["listing_keys"] = sorted(listing_keys)
        report["coverage"] = "paused for scheduled refresh"
        return report
    if report["blocked_details"]:
        report["errors"].append(f"{report['blocked_details']} detail links were disallowed by source policy")
    if report["errors"]:
        report["coverage"] = "incomplete"
    return report
