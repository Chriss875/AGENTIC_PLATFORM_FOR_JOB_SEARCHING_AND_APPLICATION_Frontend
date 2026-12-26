"""Read careers pages that only show their jobs after running JavaScript."""

import asyncio
import re
from types import SimpleNamespace
from urllib.parse import urlsplit

from playwright.async_api import async_playwright
import requests

from scrape_sources import Client, USER_AGENT

SETTLE_MS = 7000
JOB_SEARCH = re.compile(r"job|vacanc|requisition|recruit|career|search", re.I)


def check_status(reply):
    """Pass the browser's status and Retry-After to the scheduler's access policy."""
    if reply.status < 400:
        return
    failure = requests.Response()
    failure.status_code = reply.status
    failure.url = reply.url
    failure.headers.update(reply.headers)
    failure.raise_for_status()


class BrowserReader:
    """Open one source's pages in the installed Chrome, under the same robots rules and delay as Client."""

    def __init__(self, client):
        self.client = client
        self.playwright = self.browser = None

    async def close(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def read(self, url, capture=None):
        """Open a page, trying once more when the source's own server drops the request."""
        try:
            return await self.open(url, capture)
        except requests.HTTPError as error:
            if (error.response.status_code < 500 or error.response.status_code == 503
                    or error.response.headers.get("Retry-After")):
                raise
            await asyncio.sleep(10)
            return await self.open(url, capture)

    async def open(self, url, capture):
        """Return the rendered HTML, plus the JSON replies whose address contains `capture`."""
        client = self.client
        if urlsplit(url).netloc != client.host or not client.robots.can_fetch(USER_AGENT, url):
            raise ValueError("Source robots policy disallows this URL")
        if self.browser is None:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(channel="chrome", headless=True)
        await asyncio.sleep(client.delay)
        context = await self.browser.new_context(user_agent=USER_AGENT)
        provider_clients = {}
        try:
            page = await context.new_page()

            blocked_searches = []
            failed_searches = []
            replies = []
            provider_lock = asyncio.Lock()

            def is_capture(request):
                return capture and capture in urlsplit(request.url).path

            def is_job_search(request):
                path = urlsplit(request.url)
                return request.resource_type in {"xhr", "fetch"} and (
                    is_capture(request) or path.netloc == client.host and JOB_SEARCH.search(path.path)
                )

            async def guard(route):
                request = route.request
                address = urlsplit(request.url)
                own_host = address.netloc == client.host
                disallowed = own_host and not client.robots.can_fetch(USER_AGENT, request.url)
                search = is_job_search(request)
                if is_capture(request) and not own_host:
                    # Cornerstone's vacancy search can use a separate API hostname.
                    if (address.scheme != "https" or not client.host.endswith(".csod.com")
                            or not re.fullmatch(r"(?:[a-z0-9-]+\.)?api\.csod\.com", address.netloc)):
                        disallowed = True
                    else:
                        async with provider_lock:
                            if address.netloc not in provider_clients:
                                try:
                                    provider_clients[address.netloc] = await asyncio.to_thread(
                                        Client, request.url, client.delay
                                    )
                                except (ValueError, requests.RequestException) as error:
                                    provider_clients[address.netloc] = error
                            provider = provider_clients[address.netloc]
                            if isinstance(provider, Exception):
                                disallowed = True
                            else:
                                disallowed = not provider.robots.can_fetch(USER_AGENT, request.url)
                                if not disallowed and not failed_searches:
                                    await asyncio.sleep(provider.delay)
                if disallowed and search:
                    blocked_searches.append(request.url)
                if (disallowed or search and failed_searches
                        or request.resource_type in {"image", "media", "font"}):
                    await route.abort()
                else:
                    await route.continue_()

            def handle_response(reply):
                if not is_job_search(reply.request):
                    return
                if reply.status >= 400:
                    failed_searches.append(reply)
                elif capture and capture in urlsplit(reply.url).path and reply.request.method != "OPTIONS":
                    replies.append(reply)

            await page.route("**/*", guard)
            page.on("response", handle_response)
            response = await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            check_status(response)
            await page.wait_for_timeout(SETTLE_MS)
            if urlsplit(page.url).netloc != client.host:
                raise ValueError("Off-source redirect; needs a separately inspected adapter")
            if blocked_searches:
                # Keep the actual robots fetch error so Retry-After still reaches the scheduler.
                for provider in provider_clients.values():
                    if isinstance(provider, Exception):
                        raise provider
                raise ValueError("Source robots policy disallows the job search behind this page")
            if failed_searches:
                # Prefer an explicit access or throttle signal if several requests failed.
                error = next((reply for reply in failed_searches if reply.status in {401, 403, 429, 503}),
                             failed_searches[0])
                check_status(error)
            if re.search(r"just a moment|attention required", await page.title(), re.I):
                raise ValueError("Source returned an access challenge")
            data = [await reply.json() for reply in replies]
            return SimpleNamespace(text=await page.content(), data=data)
        finally:
            for provider in provider_clients.values():
                if isinstance(provider, Client):
                    provider.session.close()
            await context.close()
