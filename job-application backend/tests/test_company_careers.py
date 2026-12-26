from datetime import datetime, timezone
import unittest

from bs4 import BeautifulSoup

from company_careers import successfactors_detail, successfactors_links


URL = "https://careers.example.com/job/Finance-Officer/123/"
DETAIL = """
<meta itemprop="addressLocality" content="Geita">
<meta itemprop="addressCountry" content="{country}">
<meta itemprop="validThrough" content="{closing}">
<h1 itemprop="title">Finance Officer</h1>
<div itemprop="description">Support budgeting and reporting.</div>
"""


class CompanyCareersTests(unittest.TestCase):
    def test_deduplicates_listing_links(self):
        soup = BeautifulSoup(
            '<a href="/job/Finance-Officer/123/">Job</a>'
            '<a href="/job/Finance-Officer/123/?feed=home">Duplicate</a>',
            "html.parser",
        )
        self.assertEqual(successfactors_links(soup, "https://careers.example.com/search/"), [URL])

    def test_preserves_explicit_utc_deadline(self):
        posting = successfactors_detail(
            DETAIL.format(country="TZ", closing="Wed Jan 06 21:00:00 UTC 2027"), URL, "Employer"
        )
        self.assertEqual(posting["deadline_at"], datetime(2027, 1, 6, 21, tzinfo=timezone.utc))

    def test_leaves_missing_deadline_for_importer_to_reject(self):
        posting = successfactors_detail(DETAIL.format(country="TZ", closing=""), URL, "Employer")
        self.assertIsNone(posting["deadline_at"])

    def test_excludes_non_tanzanian_roles(self):
        self.assertIsNone(successfactors_detail(DETAIL.format(country="KE", closing=""), URL, "Employer"))
