import asyncio
from datetime import timedelta
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from crawlee import ConcurrencySettings, Request
from crawlee.configuration import Configuration
from crawlee.crawlers import BasicCrawler
from crawlee.events import LocalEventManager
from crawlee.storage_clients import FileSystemStorageClient
from crawlee.storages import RequestQueue
import psycopg
import requests
from scrape_sources import api_postings, Client, listing_links, new_report, next_page, parse_detail, persist_posting


async def crawl_board(source, database_url, page_budget, storage_dir, run_id):
    name, seed, mode = source["source_key"], source["seed_url"], source["adapter"]
    report = new_report(name)
    report["engine"] = "crawlee"
    try:
        client = await asyncio.to_thread(Client, seed)
    except (ValueError, requests.RequestException) as error:
        report["errors"].append(str(error)[:350])
        report["coverage"] = "incomplete"
        return report

    def allowed(url):
        address = urlparse(url)
        return address.scheme == "https" and address.netloc == client.host and client.robots.can_fetch(
            client.session.headers["User-Agent"], url
        )

    config = Configuration(storage_dir=str(storage_dir), purge_on_start=False)
    storage = FileSystemStorageClient()
    queue = await RequestQueue.open(name=f"board-{run_id}", configuration=config, storage_client=storage)
    crawler = BasicCrawler(
        request_manager=queue,
        configuration=config,
        storage_client=storage,
        event_manager=LocalEventManager(),
        id=run_id,
        concurrency_settings=ConcurrencySettings(min_concurrency=1, max_concurrency=1, desired_concurrency=1),
        max_request_retries=0,  # Client already retries transient errors at the source's crawl delay.
        use_session_pool=False,
        retry_on_blocked=False,
        request_handler_timeout=timedelta(minutes=10),
        statistics_log_format="inline",
    )
    expired_links = set()
    listing_keys = set()
    report["blocked_details"] = 0

    @crawler.failed_request_handler
    async def failed(context, error):
        report["errors"].append(f"{context.request.url}: {type(error).__name__}: {error}"[:350])
        status = error.response.status_code if isinstance(error, requests.HTTPError) and error.response is not None else None
        if status in {401, 403, 429} or isinstance(error, psycopg.Error) or "access challenge" in str(error):
            crawler.stop("Source access or database write failed")

    try:
        with psycopg.connect(database_url, autocommit=True) as connection:
            @crawler.router.handler("listing")
            async def discover(context):
                url = context.request.url
                listing_keys.add(context.request.unique_key)
                if mode in {"cv", "portal", "kazi", "ekazi"}:
                    def import_feed():
                        for posting in api_postings(client, url, mode, page_budget or 0, report):
                            persist_posting(connection, name, posting, report)
                    await asyncio.to_thread(import_feed)
                    return

                response = await asyncio.to_thread(client.get, url)
                soup = BeautifulSoup(response.text, "html.parser")
                links = listing_links(soup, url, client, mode, expired_links, report)
                report["pages"] += 1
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
                    elif page_budget is None or report["pages"] < page_budget:
                        details.append(next_request)
                    else:
                        report["coverage"] = "page limit reached"
                print(f"{name}: listing page {report['pages']}, {len(links)} candidate links", flush=True)
                await context.add_requests(details)

            @crawler.router.handler("detail")
            async def extract(context):
                url = context.request.url
                report["discovered"] += 1
                response = await asyncio.to_thread(client.get, url)
                link, posting = parse_detail(response, url, mode, report)
                if posting:
                    posting["source_url"] = link
                    persist_posting(connection, name, posting, report)

            await crawler.run([Request.from_url(seed, label="listing")], purge_request_queue=False)
    finally:
        client.session.close()
    if report["blocked_details"]:
        report["errors"].append(f"{report['blocked_details']} detail links were disallowed by source policy")
    if report["errors"]:
        report["coverage"] = "incomplete"
    return report
