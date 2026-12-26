from datetime import datetime, timezone
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from bs4 import BeautifulSoup
import requests

from browser_pages import BrowserReader

from official_careers import (
    BROWSER_NEWS_ADAPTER, MONITOR_ADAPTER, MONITOR_TZ_ADAPTER, added_items, atcl_detail, atcl_links, bayer_links, cornerstone_postings, dse_links, monitor_items, monitored_postings, ncba_detail, ncba_links, oracle_posting, oracle_postings, perseus_posting, search_links, street_address_detail,
    talentbrew_links, tpc_postings, watch_links, workday_posting, workday_postings,
)
from scrape_sources import Client, EAT, RobotsUnavailable, USER_AGENT, access_failure, new_report, nmb_portal_copies, official_copies, requisition_key, same_employer, workday_deadline_corrections


class OfficialCareersTests(unittest.TestCase):
    def test_dse_listing_stays_within_its_careers_section(self):
        url = "https://dse.co.tz/en/about/job-opportunities-at-dse"
        html = """<main>
            <a href="/en/about/job-opportunities-at-dse/accountant">Accountant</a>
            <a href="/en/about/press">News</a>
            </main>"""
        self.assertEqual(dse_links(BeautifulSoup(html, "html.parser"), url), [url + "/accountant"])

    def test_melia_preserves_tanzania_deadline(self):
        posting = street_address_detail(
            """<meta itemprop="streetAddress" content="Arusha, TZ">
            <meta itemprop="validThrough" content="Sun Jan 10 21:00:00 UTC 2027">
            <h1 itemprop="title">Sales Manager</h1>
            <div itemprop="description">Coordinate sales.</div>""",
            "https://careers.melia.com/job/example/123/",
            "Meliá",
        )
        self.assertEqual(posting["deadline_at"], datetime(2027, 1, 10, 21, tzinfo=timezone.utc))

    def test_melia_skips_jobs_outside_tanzania(self):
        html = '<meta itemprop="streetAddress" content="Nairobi, KE"><h1 itemprop="title">Sales Manager</h1>'
        self.assertIsNone(street_address_detail(html, "https://careers.melia.com/job/example/123/", "Meliá"))

    def test_melia_does_not_infer_a_deadline(self):
        html = """<meta itemprop="streetAddress" content="Arusha, TZ">
                  <h1 itemprop="title">Sales Manager</h1><div itemprop="description">Coordinate sales.</div>"""
        posting = street_address_detail(html, "https://careers.melia.com/job/example/123/", "Meliá")
        self.assertIsNone(posting["deadline_at"])

    def test_search_ignores_worldwide_fallback_jobs(self):
        html = """There are currently no open positions matching " Tanzania ". The 10 most recent jobs are listed.
                  <a href="/job/Oslo-Analyst/12345/">Analyst</a>"""
        self.assertEqual(search_links(BeautifulSoup(html, "html.parser"), "https://jobs.example.com/search/"), [])

    def test_search_reads_jobs_under_a_site_path(self):
        page = BeautifulSoup('<a href="/ey/job/Dar-Auditor/123/?feed=1">Auditor</a>', "html.parser")
        self.assertEqual(search_links(page, "https://careers.example.com/ey/search/?q=Tanzania"),
                         ["https://careers.example.com/ey/job/Dar-Auditor/123/"])

    def test_search_reports_an_unknown_layout(self):
        with self.assertRaises(ValueError):
            search_links(BeautifulSoup("<p>Welcome</p>", "html.parser"), "https://jobs.example.com/search/")

    def test_address_with_postcode_identifies_tanzania(self):
        html = """<meta itemprop="streetAddress" content="Nairobi, KE, 00100">
                  <meta itemprop="streetAddress" content="DAR ES SALAAM, TZ, 11101">
                  <h1 itemprop="title">Analyst</h1><div itemprop="description">Plan sales.</div>"""
        self.assertEqual(street_address_detail(html, "https://x.example/job/a/1/", "JTI")["location"], "DAR ES SALAAM")

    def test_country_only_address_uses_the_locality(self):
        html = """<meta itemprop="addressLocality" content="Geita"><meta itemprop="addressCountry" content="TZ">
                  <h1 itemprop="title">Fitter</h1><div itemprop="description">Repair rigs.</div>"""
        self.assertEqual(street_address_detail(html, "https://x.example/job/a/1/", "AUMS")["location"], "Geita")


class MonitoredPostingsTests(unittest.TestCase):
    def test_imports_only_postings_with_explicit_tanzania_location_and_own_advert_url(self):
        job = {
            "@type": ["JobPosting", "Thing"],
            "url": "/jobs/analyst",
            "title": "Analyst",
            "description": "<p>Analyse payments.</p>",
            "validThrough": "2027-01-15",
            "jobLocation": [
                {"address": {"addressCountry": "KE", "addressLocality": "Nairobi"}},
                {"address": {"addressCountry": {"name": "TZ"}, "addressLocality": "Arusha"}},
            ],
        }
        html = '<script type="application/ld+json">' + json.dumps({"@graph": [
            job,
            dict(job, url="/jobs/engineer", validThrough=None),
            dict(job, url="https://other.example/job/analyst"),
            dict(job, url="/careers/"),
            dict(job, jobLocation=[job["jobLocation"][0]]),
        ]}) + '</script>'
        analyst, engineer = monitored_postings(html, "https://employer.example/careers", "Employer")
        self.assertEqual(analyst["source_url"], "https://employer.example/jobs/analyst")
        self.assertEqual(analyst["location"], "Arusha")
        self.assertEqual(analyst["deadline_at"], datetime(2027, 1, 15, 23, 59, 59, tzinfo=EAT))
        self.assertIsNone(engineer["deadline_at"])


class BayerSearchTests(unittest.TestCase):
    def test_tanzania_search_requires_full_results_from_the_applied_filter(self):
        url = "https://jobs.bayer.com/jobs"
        job = {"originalURL": "graduate-trainee-program-tanzania/job/JR10003948",
               "locations": [{"countryAbbr": "TZ"}]}
        data = {"params": {"filter": {"country": ["Tanzania, United Republic of"]}},
                "jobs": [job], "totalJob": 1}
        def page(search):
            return "<script>window.__PRELOAD_STATE__ = " + json.dumps({"jobSearch": search}) + ";</script>"
        links = bayer_links(page(data), url)
        self.assertEqual(links, ["https://jobs.bayer.com/graduate-trainee-program-tanzania/job/JR10003948"])
        self.assertEqual(requisition_key(links[0]), "workday:bayer|JR10003948")
        for invalid in ({**data, "params": {"filter": {}}}, {**data, "totalJob": 2},
                        {**data, "jobs": [{**job, "locations": [{"countryAbbr": "KE"}]}]}):
            with self.assertRaises(ValueError):
                bayer_links(page(invalid), url)


class CitiSearchTests(unittest.TestCase):
    url = "https://jobs.citi.com/location/dar-es-salaam/287/149590-160260-160263/4"

    def test_empty_results_exclude_response_errors(self):
        empty = """<section id="search-results" data-total-job-results="0">
            <h2 class="sr-heading">0 Jobs in Dar es Salaam</h2>
            <section id="search-results-list"><p id="no-results">No results found</p></section>
        </section>"""
        self.assertEqual(talentbrew_links(BeautifulSoup(empty, "html.parser"), self.url, "Dar es Salaam"), [])
        for html in (empty.replace("no-results", "error"), empty.replace("Dar es Salaam", "London")):
            with self.assertRaises(ValueError):
                talentbrew_links(BeautifulSoup(html, "html.parser"), self.url, "Dar es Salaam")

    def test_job_links_are_scoped_to_the_result_widget(self):
        html = """<a href="/job/other/role/287/123">Unrelated role</a>
            <section id="search-results" data-total-job-results="1">
                <h2 class="sr-heading">1 Job in Dar es Salaam</h2>
                <section id="search-results-list">
                    <a href="/job/dar-es-salaam/analyst/287/123?tracking=1">Analyst</a>
                </section>
            </section>"""
        self.assertEqual(talentbrew_links(BeautifulSoup(html, "html.parser"), self.url, "Dar es Salaam"),
                         ["https://jobs.citi.com/job/dar-es-salaam/analyst/287/123"])


    def test_g4s_requires_the_country_facet_even_when_the_heading_says_tanzania(self):
        url = "https://careers.g4s.com/en/location/tanzania-jobs/3072/149590/2"
        page = """<section id="search-results" data-total-job-results="0" data-facet-term="149590">
            <h2 id="search-results-headline-label">Jobs in Tanzania</h2>
            <section id="search-results-list"><p id="no-results">No results found</p></section>
        </section>"""
        self.assertEqual(talentbrew_links(BeautifulSoup(page, "html.parser"), url, "Tanzania"), [])
        with self.assertRaisesRegex(ValueError, "did not apply the Tanzania country filter"):
            talentbrew_links(BeautifulSoup(page.replace('data-facet-term="149590"', ''), "html.parser"),
                             url, "Tanzania")


class RecruitmentPortalDedupTests(unittest.TestCase):
    def test_earlier_workday_deadline_requires_the_same_requisition(self):
        home = "https://fourseasons.wd3.myworkdayjobs.com"
        advert = home + "/search/job/Four-Seasons-Serengeti/Director-of-Housekeeping_REQ10395903"
        same_role = home + "/en-US/search/job/Four-Seasons-Serengeti/Director-of-Housekeeping_REQ10395903"
        other_role = same_role.replace("REQ10395903", "REQ10395904")
        later = datetime(2027, 1, 15, 23, 59, 59, tzinfo=EAT)
        confirmed = datetime(2027, 1, 14, 23, 59, 59, tzinfo=EAT)
        corrections = list(workday_deadline_corrections([
            (1, advert, same_role, confirmed.isoformat(), later),
            (2, advert, other_role, confirmed.isoformat(), later),
            (3, advert, same_role, later.isoformat(), confirmed),
            (4, advert, same_role, None, later),
        ]))
        self.assertEqual(corrections, [(1, confirmed)])

    def test_nmb_application_landing_page_links_cross_posts_without_combining_other_roles(self):
        url = "https://careers.nmbbank.co.tz/nmb_career/career.aspx"
        close = datetime(2027, 1, 1, 23, 59, tzinfo=EAT)
        jobs = [
            (1, "Manager; Syndication", "NMB Bank", close, "ajiracotz", url, "Head Office"),
            (3, "Manager; Syndication", "NMB Bank Plc", close, "work.tz", url + "#position_2", "Dar es Salaam"),
            (4, "Manager; Agency & Documentation", "NMB Bank Plc", close, "work.tz", url, "Dar es Salaam"),
            (5, "Manager; Syndication", "NMB Bank Plc", close, "jobstanzania", url, "Mwanza"),
        ]
        self.assertEqual(list(nmb_portal_copies(jobs)), [(1, 3)])
        another = (6, "Manager; Syndication", "NMB Bank Plc", close, "work.tz", url, "Dar es Salaam")
        self.assertEqual(list(nmb_portal_copies([*jobs, another])), [])


class BrowserAccessTests(unittest.IsolatedAsyncioTestCase):
    async def test_job_search_throttle_surfaces_even_if_document_loaded(self):
        host = "careers.example"
        response = SimpleNamespace(
            status=429, url=f"https://{host}/search/jobs", headers={"retry-after": "1200"},
            request=SimpleNamespace(url=f"https://{host}/search/jobs", resource_type="fetch", method="GET"),
        )

        class Page:
            route = AsyncMock()
            title = AsyncMock(return_value="Careers")
            content = AsyncMock(return_value="<p>No vacancies</p>")

            def on(self, event, callback):
                self.callback = callback

            async def goto(self, address, **kwargs):
                self.callback(response)
                return SimpleNamespace(status=200, url=address)

            async def wait_for_timeout(self, timeout):
                pass

        page = Page()
        page.url = f"https://{host}/careers"
        ctx = SimpleNamespace(new_page=AsyncMock(return_value=page), close=AsyncMock())
        client = SimpleNamespace(host=host, delay=2, robots=SimpleNamespace(can_fetch=lambda *_: True))
        browser = BrowserReader(client)
        browser.browser = SimpleNamespace(new_context=AsyncMock(return_value=ctx))
        with patch("browser_pages.asyncio.sleep", new_callable=AsyncMock):
            with self.assertRaises(requests.HTTPError) as error:
                await browser.read(page.url)
        policy = access_failure(error.exception)
        self.assertEqual(policy["reason"], "HTTP 429")
        self.assertIn("retry_at", policy)
        self.assertEqual(error.exception.response.headers["Retry-After"], "1200")
        page.content.assert_not_awaited()
        ctx.close.assert_awaited_once()


    async def test_cornerstone_search_with_unreadable_robots_is_aborted(self):
        seed = "https://employer.csod.com/careers"
        api = "https://eu-cdg.api.csod.com/rec-job-search/external/jobs"
        request = SimpleNamespace(url=api, resource_type="fetch")
        route = SimpleNamespace(request=request, abort=AsyncMock(), continue_=AsyncMock())

        class UnreadableRobots:
            def __init__(self, url, delay):
                assert url == api and delay == 2
                raise ValueError("Source returned HTML instead of robots.txt")

        class Page:
            url = seed
            def on(self, event, callback):
                pass

            wait_for_timeout = AsyncMock()

            async def route(self, glob, handler):
                self.guard = handler

            async def goto(self, address, **kwargs):
                await self.guard(route)
                return SimpleNamespace(status=200, url=address)

        ctx = SimpleNamespace(new_page=AsyncMock(return_value=Page()), close=AsyncMock())
        client = SimpleNamespace(host="employer.csod.com", delay=2, robots=SimpleNamespace(can_fetch=lambda *_: True))
        browser = BrowserReader(client)
        browser.browser = SimpleNamespace(new_context=AsyncMock(return_value=ctx))
        with (patch("browser_pages.asyncio.sleep", new_callable=AsyncMock),
              patch("browser_pages.Client", UnreadableRobots)):
            with self.assertRaisesRegex(ValueError, "HTML instead of robots"):
                await browser.read(seed, capture="/rec-job-search/external/jobs")
        route.abort.assert_awaited_once()
        route.continue_.assert_not_called()


class WorkdayTests(unittest.TestCase):
    info = {
        "title": "Crop System Agronomist", "location": "Arusha, Tanzania", "country": {"descriptor": "Tanzania"},
        "endDate": "2027-01-15", "jobDescription": "<p>Advise farmers.</p>",
        "externalUrl": "https://bayer.wd103.myworkdayjobs.com/Site/job/Arusha-Tanzania/Agronomist_JR10003055",
    }

    def test_job_closes_the_day_before_its_end_date(self):
        posting = workday_posting(self.info, "Bayer Tanzania")
        self.assertEqual(posting["deadline_at"], datetime(2027, 1, 14, 23, 59, 59, tzinfo=EAT))
        self.assertEqual(posting["posting_text"], "Advise farmers.")

    def test_missing_end_date_is_left_for_the_importer_to_reject(self):
        self.assertIsNone(workday_posting({**self.info, "endDate": None}, "Bayer")["deadline_at"])

    def test_skips_other_countries(self):
        info = {**self.info, "location": "Nairobi", "country": {"descriptor": "Kenya"}}
        self.assertIsNone(workday_posting(info, "Bayer"))

    def test_feed_reads_every_result_page_once(self):
        calls = []
        offsets = []
        total = 101

        class Response:
            is_redirect = False

            def __init__(self, data):
                self.data = data

            def raise_for_status(self):
                pass

            def json(self):
                return self.data

        class FakeClient:
            host = "bayer.wd103.myworkdayjobs.com"

            def __init__(self, repeat=False):
                self.repeat = repeat

            def raw(self, url, method="GET", payload=None):
                calls.append(url)
                if method == "GET":
                    return Response({"jobPostingInfo": WorkdayTests.info})
                offset = payload["offset"]
                offsets.append(offset)
                start = 0 if self.repeat else offset
                paths = [{"externalPath": f"/job/a/J_{n}"} for n in range(start, min(start + 17, total))]
                return Response({"total": total if offset == 0 else 0, "jobPostings": paths})

        report = new_report("bayer")
        jobs = list(workday_postings(FakeClient(), "https://bayer.wd103.myworkdayjobs.com/en-US/Site", "Bayer", report))
        self.assertEqual((len(jobs), report["pages"], report["discovered"], report["coverage"]), (101, 6, 101, "complete"))
        self.assertEqual(calls[0], "https://bayer.wd103.myworkdayjobs.com/wday/cxs/bayer/Site/jobs")
        self.assertEqual(offsets, [0, 17, 34, 51, 68, 85])

        with self.assertRaisesRegex(ValueError, "no new job links"):
            list(workday_postings(FakeClient(repeat=True), "https://bayer.wd103.myworkdayjobs.com/Site",
                                  "Bayer", new_report("bayer")))

    def test_board_links_share_one_job_number(self):
        base = "https://bayer.wd103.myworkdayjobs.com"
        keys = {requisition_key(base + path) for path in (
            "/Site/job/Mbeya/Trainee---Tanzania_JR10003948",
            "/en-US/Site/job/Mbeya-Tanzania/Trainee_JR10003948?country=1",
            "/en-US/Site/job/Mbeya-Tanzania/Trainee_JR10003948/apply",
        )}
        self.assertEqual(keys, {"workday:bayer|JR10003948"})
        self.assertIsNone(requisition_key(base + "/en-US/Site"))
        self.assertIsNone(requisition_key("https://ajira.co.tz/jobs/trainee_JR10003948"))


class OracleTests(unittest.TestCase):
    site = "https://ehkn.fa.ca2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001"
    info = {
        "Title": "UG Mechanical Fitter", "PrimaryLocation": "Tarime, Mara Region, Tanzania",
        "PrimaryLocationCountry": "TZ", "ExternalPostedEndDate": "2027-01-01T00:00:00+00:00",
        "ExternalDescriptionStr": "<p>Maintain equipment.</p>", "ExternalQualificationsStr": "<p>Trade test.</p>",
    }

    def test_midnight_end_closes_the_day_before(self):
        posting = oracle_posting(self.info, self.site + "/job/1", "Barrick")
        self.assertEqual(posting["deadline_at"], datetime(2026, 12, 31, 23, 59, 59, tzinfo=EAT))
        self.assertEqual(posting["posting_text"], "Maintain equipment.\nTrade test.")

    def test_timed_end_is_kept_and_missing_end_is_not_invented(self):
        timed = oracle_posting({**self.info, "ExternalPostedEndDate": "2026-12-31T12:24:00+00:00"}, "u", "Airtel")
        self.assertEqual(timed["deadline_at"].isoformat(), "2026-12-31T12:24:00+00:00")
        self.assertIsNone(oracle_posting({**self.info, "ExternalPostedEndDate": None}, "u", "Airtel")["deadline_at"])

    def test_feed_reads_every_page_and_keeps_only_tanzania(self):
        details = []

        class Response:
            def __init__(self, item):
                self.item = item

            def raise_for_status(self):
                pass

            def json(self):
                return {"items": [self.item]}

        class FakeClient:
            host = "ehkn.fa.ca2.oraclecloud.com"

            def raw(self, url):
                if "Details" in url:
                    details.append(url)
                    return Response(OracleTests.info)
                start = int(url.split("offset=")[1].split(",")[0])
                jobs = [{"Id": str(n), "PrimaryLocationCountry": "TZ" if n == 200 else "ZM",
                         "secondaryLocations": [{"CountryCode": "TZ"}] if n == 5 else []}
                        for n in range(start, min(start + 200, 201))]
                return Response({"TotalJobsCount": 201, "requisitionList": jobs})

        report = new_report("barrick")
        jobs = list(oracle_postings(FakeClient(), self.site, "Barrick", report))
        self.assertEqual([job["source_url"] for job in jobs], [self.site + "/job/5", self.site + "/job/200"])
        self.assertEqual((report["pages"], report["discovered"], report["coverage"]), (2, 2, "complete"))
        self.assertIn("siteNumber=CX_1001", details[0])

    def test_board_links_share_one_job_number(self):
        for path in ("/job/243675/?utm_medium=jobboard", "/jobs/preview/243675?source=zoom", "/requisitions/preview/243675"):
            self.assertEqual(requisition_key(self.site + path), "oracle:ehkn|243675")
        self.assertIsNone(requisition_key(self.site + "/requisitions"))


class LocalEmployerTests(unittest.TestCase):
    def test_tpc_grid_date_stays_open_through_its_local_day(self):
        class FakeClient:
            host = "onesuite.tpc.co.tz"

            def raw(self, url):
                return self

            def raise_for_status(self):
                pass

            def json(self):
                return {"Data": [{"staffRequisitionID": 108, "PositionTitle": "SHE Controller",
                                  "Province": "Moshi - Kilimanjaro", "ClosingDate": "/Date(1798578000000)/"},
                                 {"staffRequisitionID": 109, "PositionTitle": "Clerk", "ClosingDate": None}]}

        jobs = list(tpc_postings(FakeClient(), "https://onesuite.tpc.co.tz/Account/Recruitment", "TPC", new_report("tpc")))
        self.assertEqual(jobs[0]["deadline_at"], datetime(2026, 12, 30, 23, 59, 59, tzinfo=EAT))
        self.assertEqual(jobs[0]["location"], "Moshi - Kilimanjaro")
        self.assertIsNone(jobs[1]["deadline_at"])
        self.assertNotEqual(jobs[0]["source_url"], jobs[1]["source_url"])

    def test_ncba_reads_only_tanzania_adverts(self):
        html = """<header>Menu</header><main><div><h1>Relationship Manager: SME</h1></div>
            <div><p>Country:</p>{}</div><div><p>Closing on:</p> 28 December 2026</div><p>Manage a portfolio.</p></main>"""
        posting = ncba_detail(html.format("Tanzania"), "https://ncbagroup.com/blog/job/x/", "NCBA")
        self.assertEqual(posting["deadline_at"], datetime(2026, 12, 28, 23, 59, 59, tzinfo=EAT))
        self.assertIn("Manage a portfolio.", posting["posting_text"])
        self.assertIsNone(ncba_detail(html.format("Kenya"), "https://ncbagroup.com/blog/job/x/", "NCBA"))
        soup = BeautifulSoup('<a href="/blog/job/x/?a=1">x</a><a href="/blog/news/">n</a>', "html.parser")
        self.assertEqual(ncba_links(soup, "https://ncbagroup.com/careers/join-our-team/"), ["https://ncbagroup.com/blog/job/x/"])

    def test_watch_fails_when_the_empty_message_disappears(self):
        self.assertEqual(watch_links(BeautifulSoup("No Open Position Available", "html.parser"), "u"), [])
        with self.assertRaises(ValueError):
            watch_links(BeautifulSoup("Branch Manager, apply now", "html.parser"), "u")


class PerseusTests(unittest.TestCase):
    def test_reads_pdf_text_for_tanzania_only(self):
        text = "HR MANAGER Location: Nyanzaga Mine\n Site, Tanzania Employment: Fixed. Applications close on 08th January 2027. Only"
        posting = perseus_posting(text, "HR Manager", "https://perseusmining.com/a.pdf", "Perseus")
        self.assertEqual(posting["location"], "Nyanzaga Mine Site, Tanzania")
        self.assertEqual(posting["deadline_at"], datetime(2027, 1, 8, 23, 59, 59, tzinfo=EAT))
        self.assertIsNone(perseus_posting(text.replace("Tanzania", "Ghana"), "HR Manager", "u", "Perseus"))


class PageMonitorTests(unittest.TestCase):
    url = "https://example.co.tz/careers"

    def test_reports_only_new_adverts(self):
        before = "<header>News 1</header><p>Our Openings</p><p>Posted 2 days ago</p>"
        after = "<header>News 2</header><p>Our Openings</p><p>Posted 3 days ago</p><a href='/uploads/Fitter.pdf'>Fitter</a>"
        old, new = (monitor_items(html, self.url, MONITOR_ADAPTER) for html in (before, after))
        self.assertEqual(added_items(old, old), [])
        self.assertEqual(added_items(new, old), ["Fitter", "https://example.co.tz/uploads/Fitter.pdf"])

    def test_worldwide_page_reports_only_tanzanian_places(self):
        old = monitor_items("<p>Clerk</p><p>Dar es Salaam</p>", self.url, MONITOR_TZ_ADAPTER)
        new = monitor_items("<p>Clerk</p><p>Dar es Salaam</p><p>Nairobi</p><p>Dar es Salaam</p>", self.url, MONITOR_TZ_ADAPTER)
        self.assertEqual(added_items(new, old), ["Dar es Salaam"])

    def test_news_page_reports_only_vacancies(self):
        page = "<p>Waziri atembelea ofisi</p><p>Tangazo la nafasi za kazi</p><p>Sales Vacancies</p>"
        self.assertEqual(monitor_items(page, self.url, BROWSER_NEWS_ADAPTER), ["Tangazo la nafasi za kazi", "Sales Vacancies"])

    def test_page_without_text_fails_visibly(self):
        with self.assertRaises(ValueError):
            monitor_items("<div id=app></div>", self.url, MONITOR_TZ_ADAPTER)

    def test_search_results_kept_in_a_script(self):
        page = '<script>x={"eagerLoadRefineSearch":{"data":{"jobs":[%s]}},"y":1}</script>'
        job = '{"title":"Driver","city":"Arusha","country":"Tanzania","jobId":"7"},{"title":"Cook","country":"Kenya"}'
        self.assertEqual(monitor_items(page % job, self.url, MONITOR_TZ_ADAPTER), ["Driver (Arusha, 7)"])
        self.assertEqual(monitor_items(page % "", self.url, MONITOR_TZ_ADAPTER), [])


class BrowserPageTests(unittest.TestCase):
    def test_atcl_listing_must_match_its_own_count(self):
        link = '<a href="/vacancies/4c5a9001-1f21-47a9-afe8-6af98bfa5673">Captain</a>'
        page = "https://recruitment.atcl.co.tz/"
        self.assertEqual(len(atcl_links(BeautifulSoup("1 position open" + link, "html.parser"), page)), 1)
        with self.assertRaises(ValueError):
            atcl_links(BeautifulSoup("2 positions open" + link, "html.parser"), page)

    def test_atcl_detail_reads_location_and_deadline(self):
        html = """<nav>Sign in</nav><h1>Captain - 50 Posts</h1><p>Closes in 36 days</p><p>Dar es salam, Tanzania</p>
            <p>Must hold a licence.</p><p>Deadline: 31 Jan, 2027</p>"""
        posting = atcl_detail(html, "https://recruitment.atcl.co.tz/vacancies/x", "Air Tanzania")
        self.assertEqual((posting["title"], posting["location"]), ("Captain", "Dar es salam, Tanzania"))
        self.assertEqual(posting["deadline_at"], datetime(2027, 1, 31, 23, 59, 59, tzinfo=EAT))

    def test_cornerstone_keeps_tanzania_and_never_invents_a_description(self):
        def job(number, country):
            return {"requisitionId": number, "displayJobTitle": "Auditor", "locations": [{"country": country}],
                    "externalDescription": "&lt;&lt;INTERNAL JOB DESCRIPTION&gt;&gt;", "postingExpirationDate": "30/12/2026"}

        report = new_report("yas")
        replies = [{"data": {"totalCount": 2, "requisitions": [job(1, "TZ"), job(2, "KE")]}}]
        url = "https://axian-group.csod.com/ux/ats/careersite/1/home?c=axian-group&country=tz"
        jobs = list(cornerstone_postings(replies, url, "Yas", report))
        self.assertEqual([item["source_url"] for item in jobs],
                         ["https://axian-group.csod.com/ux/ats/careersite/1/home/requisition/1?c=axian-group"])
        self.assertEqual(jobs[0]["deadline_at"], datetime(2026, 12, 29, 23, 59, 59, tzinfo=EAT))
        self.assertIn("See the employer's page", jobs[0]["posting_text"])
        with self.assertRaises(ValueError):
            list(cornerstone_postings([], url, "Yas", report))


class OfficialCopyTests(unittest.TestCase):
    day = datetime(2027, 1, 8, 23, 59, 59, tzinfo=EAT)

    def test_employer_spellings(self):
        self.assertTrue(same_employer("Perseus Mining (Nyanzaga)", "Perseus Mining (Tanzania) Limited (SMLC)"))
        self.assertTrue(same_employer("Air Tanzania (ATCL)", "Air Tanzania Company Limited"))
        self.assertFalse(same_employer("Geita Gold Mining", "Geita Town Council"))
        self.assertFalse(same_employer("", "NMB Bank"))

    def test_board_copies_join_the_employers_own_advert(self):
        jobs = [(1, "HR Manager", "Perseus Mining Limited", self.day), (2, "HR Manager", "Perseus Mining (Nyanzaga)", self.day),
                (3, "HR Manager", "NMB Bank", self.day), (4, "HR Manager", "Perseus Mining", self.day.replace(day=20))]
        self.assertEqual(official_copies(jobs, {2}), [(1, 2)])
        self.assertEqual(official_copies(jobs, {1, 2}), [])
        self.assertEqual(official_copies(jobs, set()), [])

    def test_cornerstone_links_share_one_job_number(self):
        link = "https://axian-group.csod.com/ux/ats/careersite/1/home/requisition/6088?c=axian-group&referrer=x"
        self.assertEqual(requisition_key(link), "cornerstone:axian-group|6088")


class RobotsRetryTests(unittest.TestCase):
    site = "https://employer.example/careers"

    def response(self, status, text="", headers=None):
        response = requests.Response()
        response.status_code = status
        response.url = "https://employer.example/robots.txt"
        response._content = text.encode()
        response.headers.update(headers or {})
        return response

    @patch("scrape_sources.time.sleep")
    @patch.object(Client, "raw")
    def test_temporary_failure_retries_and_uses_the_returned_policy(self, raw, sleep):
        raw.side_effect = [
            requests.Timeout("robots request timed out"),
            self.response(200, "User-agent: *\nDisallow: /careers"),
        ]
        client = Client(self.site)
        self.addCleanup(client.session.close)
        self.assertFalse(client.robots.can_fetch(USER_AGENT, self.site))
        self.assertEqual(raw.call_count, 2)
        sleep.assert_called_once_with(10)

    @patch("scrape_sources.time.sleep")
    @patch.object(Client, "raw")
    def test_repeated_timeout_leaves_the_source_in_cooldown(self, raw, sleep):
        raw.side_effect = requests.Timeout("robots request timed out")
        with self.assertRaises(RobotsUnavailable) as error:
            Client(self.site)
        self.assertEqual(raw.call_count, 2)
        self.assertEqual(access_failure(error.exception)["reason"], "robots.txt unavailable")

    @patch("scrape_sources.time.sleep")
    @patch.object(Client, "raw")
    def test_publishers_retry_after_is_not_retried_inline(self, raw, sleep):
        raw.return_value = self.response(429, headers={"Retry-After": "3600"})
        with self.assertRaises(requests.HTTPError) as error:
            Client(self.site)
        self.assertEqual(raw.call_count, 1)
        sleep.assert_not_called()
        self.assertEqual(access_failure(error.exception)["reason"], "HTTP 429")
