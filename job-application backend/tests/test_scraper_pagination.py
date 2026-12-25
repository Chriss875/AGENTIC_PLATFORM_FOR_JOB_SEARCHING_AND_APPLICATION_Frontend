import unittest

from bs4 import BeautifulSoup

from scrape_sources import next_page


class NextPageTests(unittest.TestCase):
    def test_ignores_related_categories_on_final_page(self):
        current = "https://ajiraleo.co.tz/category/jobs/page/38/"
        html = '''
            <a href="/category/jobs/page/37/">«</a>
            <span class="page-numbers current">38</span>
            <a href="/category/next-door-liquor-store/">Next Door Liquor Store</a>
            <a rel="next" href="/category/other/page/2/">Next</a>
        '''
        self.assertIsNone(next_page(BeautifulSoup(html, "html.parser"), current))

    def test_pagination_stays_within_the_catalogue(self):
        examples = [
            ("https://ajiraleo.co.tz/category/jobs/page/37/",
             '<a class="next page-numbers" href="/category/jobs/page/38/">»</a>',
             "https://ajiraleo.co.tz/category/jobs/page/38/"),
            ("https://mabumbe.com/jobs/",
             '<a href="?mj_cursor=token&amp;mj_pg=2">Next →</a>',
             "https://mabumbe.com/jobs/?mj_cursor=token&mj_pg=2"),
            ("https://www.jobwebtanzania.com/",
             '<a href="/jobs/page/2/">Next page »</a>',
             "https://www.jobwebtanzania.com/jobs/page/2/"),
            ("https://work.tz/en/jobs/",
             '<a href="/en/jobs/page/2/">Next</a>',
             "https://work.tz/en/jobs/page/2/"),
            ("https://ajira.co.tz/jobs/",
             '<a href="/jobs/page/2/">Older →</a>',
             "https://ajira.co.tz/jobs/page/2/"),
        ]
        for current, html, expected in examples:
            with self.subTest(current=current):
                self.assertEqual(next_page(BeautifulSoup(html, "html.parser"), current), expected)

    def test_ignores_off_site_next_links(self):
        html = '<a rel="next" href="https://other.invalid/category/jobs/page/2/">Next</a>'
        current = "https://ajiraleo.co.tz/category/jobs/"
        self.assertIsNone(next_page(BeautifulSoup(html, "html.parser"), current))
