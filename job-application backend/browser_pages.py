"""Read careers pages that only show their jobs after running JavaScript."""

import asyncio
import re
from types import SimpleNamespace
from urllib.parse import urlsplit

from playwright.async_api import async_playwright
import requests

from scrape_sources import USER_AGENT

SETTLE_MS = 7000
JOB_SEARCH = re.compile(r"job|vacanc|requisition|recruit|career|search", re.I)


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
            if error.response.status_code < 500 or error.response.status_code == 503:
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
        try:
            page = await context.new_page()

            blocked_searches = []

            async def guard(route):
                request = route.request
                own_host = urlsplit(request.url).netloc == client.host
                disallowed = own_host and not client.robots.can_fetch(USER_AGENT, request.url)
                if disallowed and request.resource_type in {"xhr", "fetch"} and JOB_SEARCH.search(urlsplit(request.url).path):
                    blocked_searches.append(request.url)
                if disallowed or request.resource_type in {"image", "media", "font"}:
                    await route.abort()
                else:
                    await route.continue_()

            replies = []
            await page.route("**/*", guard)
            if capture:
                page.on("response", lambda reply: replies.append(reply) if capture in reply.url and reply.ok else None)
            response = await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            if response.status >= 400:
                failure = requests.Response()
                failure.status_code, failure.url = response.status, url
                failure.headers.update(response.headers)
                failure.raise_for_status()
            await page.wait_for_timeout(SETTLE_MS)
            if urlsplit(page.url).netloc != client.host:
                raise ValueError("Off-source redirect; needs a separately inspected adapter")
            if blocked_searches:
                # The page would show "no jobs" only because its search was not allowed to run.
                raise ValueError("Source robots policy disallows the job search behind this page")
            data = [await reply.json() for reply in replies if reply.request.method != "OPTIONS"]
            return SimpleNamespace(text=await page.content(), data=data)
        finally:
            await context.close()
