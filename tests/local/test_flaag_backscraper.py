import unittest
from unittest.mock import patch

from lxml import html as lxml_html

from juriscraper.AbstractSite import AbstractSite
from juriscraper.opinions.united_states.attorney_general.flaag import Site


def listing_html(count: int, marker: str) -> str:
    rows = []
    for i in range(count):
        day = i % 28 + 1
        node = f"/node/{marker}{i}"
        rows.append(
            "<tr>"
            f'<td headers="view-field-number-table-column"><a href="{node}">AGO {marker}-{i}</a></td>'
            f'<td headers="view-title-table-column"><a href="{node}">Title {marker} {i}</a></td>'
            f'<td><time datetime="2026-01-{day:02d}T00:00:00Z"></time></td>'
            "</tr>"
        )
    return (
        "<html><body><table><tbody>"
        + "".join(rows)
        + "</tbody></table></body></html>"
    )


async def fake_download(site):
    if "&page=1" in site.url:
        return lxml_html.fromstring(listing_html(50, "B"))
    return lxml_html.fromstring(listing_html(200, "A"))


class FlaagBackscraperTest(unittest.IsolatedAsyncioTestCase):
    async def test_second_page_rows_are_included(self):
        site = Site()
        with patch.object(AbstractSite, "_download", new=fake_download):
            await site._download_backwards(2026)
            site._process_html()

        self.assertEqual(len(site.cases), 250)
        self.assertTrue(any(c["docket"] == "AGO B-0" for c in site.cases))
        self.assertTrue(any(c["docket"] == "AGO A-199" for c in site.cases))
