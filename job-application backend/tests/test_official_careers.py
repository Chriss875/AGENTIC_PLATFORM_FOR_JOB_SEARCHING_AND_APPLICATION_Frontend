from datetime import datetime, timezone
import unittest

from bs4 import BeautifulSoup

from official_careers import dse_links, search_links, street_address_detail, workday_posting, workday_postings
from scrape_sources import EAT, new_report, requisition_key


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

            def raw(self, url, method="GET", payload=None):
                calls.append(url)
                if method == "GET":
                    return Response({"jobPostingInfo": WorkdayTests.info})
                start = payload["offset"]
                paths = [{"externalPath": f"/job/a/J_{n}"} for n in range(start, min(start + 20, 21))]
                return Response({"total": 21 if start == 0 else 0, "jobPostings": paths})

        report = new_report("bayer")
        jobs = list(workday_postings(FakeClient(), "https://bayer.wd103.myworkdayjobs.com/en-US/Site", "Bayer", report))
        self.assertEqual((len(jobs), report["pages"], report["discovered"], report["coverage"]), (21, 2, 21, "complete"))
        self.assertEqual(calls[0], "https://bayer.wd103.myworkdayjobs.com/wday/cxs/bayer/Site/jobs")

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
