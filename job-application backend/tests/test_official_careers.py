from datetime import datetime, timezone
import unittest

from bs4 import BeautifulSoup

from official_careers import dse_links, melia_detail


class OfficialCareersTests(unittest.TestCase):
    def test_dse_listing_stays_within_its_careers_section(self):
        url = "https://dse.co.tz/en/about/job-opportunities-at-dse"
        html = """<main>
            <a href="/en/about/job-opportunities-at-dse/accountant">Accountant</a>
            <a href="/en/about/press">News</a>
            </main>"""
        self.assertEqual(dse_links(BeautifulSoup(html, "html.parser"), url), [url + "/accountant"])

    def test_melia_preserves_tanzania_deadline(self):
        posting = melia_detail(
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
        self.assertIsNone(melia_detail(html, "https://careers.melia.com/job/example/123/", "Meliá"))

    def test_melia_does_not_infer_a_deadline(self):
        html = """<meta itemprop="streetAddress" content="Arusha, TZ">
                  <h1 itemprop="title">Sales Manager</h1><div itemprop="description">Coordinate sales.</div>"""
        posting = melia_detail(html, "https://careers.melia.com/job/example/123/", "Meliá")
        self.assertIsNone(posting["deadline_at"])
