import unittest
from unittest.mock import patch

from lxml import html as lxml_html

from juriscraper.AbstractSite import AbstractSite
from juriscraper.opinions.united_states.attorney_general.coloag import Site

INDEX_URL = "https://coag.gov/attorney-general-opinions/"
INDEX_HTML = """<html><body>
<content-before :layouts='{"2":{"cards":[
  {"heading":"2024 Formal AG Opinions","link":{"url":"https://coag.gov/2024-formal-ag-opinions/"}},
  {"heading":"2023 Formal AG Opinions","link":{"url":"https://coag.gov/2023-formal-ag-opinions/"}}
]}}'></content-before>
</body></html>"""


async def fake_download(site):
    if site.url == INDEX_URL:
        return lxml_html.fromstring(INDEX_HTML)
    year = "2024" if "2024" in site.url else "2023"
    return lxml_html.fromstring(
        f"<html><body><main><p>{year} page</p></main></body></html>"
    )


class ColoagBackscraperTest(unittest.IsolatedAsyncioTestCase):
    async def test_backscraper_fetches_each_year_from_the_index(self):
        site = Site()
        site.url = INDEX_URL

        with patch.object(AbstractSite, "_download", new=fake_download):
            await site._download_backwards(2023)
            self.assertIn("2023", site.html.xpath("//main/p/text()")[0])
            self.assertEqual(site.url, INDEX_URL)

            # A second year must start from the index again, not the prior page.
            await site._download_backwards(2024)
            self.assertIn("2024", site.html.xpath("//main/p/text()")[0])
            self.assertEqual(site.url, INDEX_URL)
