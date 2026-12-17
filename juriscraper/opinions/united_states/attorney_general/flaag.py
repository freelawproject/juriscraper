"""Scraper for the Florida Attorney General
CourtID: flaag
Court Short Name: Florida Attorney General
"""

import re
from datetime import date, timedelta
from urllib.parse import urljoin

from lxml import html as lxml_html
from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    base_url = "https://www.myfloridalegal.com/ag-opinions-search"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = self._listing_url(
            date.today() - timedelta(days=30), date.today()
        )
        self.request["headers"]["User-Agent"] = self.chrome_user_agent
        self.needs_special_headers = True
        self.expected_content_types = ["text/html"]
        self.back_scrape_iterable = list(range(1971, date.today().year + 1))

    @classmethod
    def _listing_url(cls, start: date, end: date) -> str:
        return (
            f"{cls.base_url}?docdate_issued_op=between"
            f"&docdate_issued[min]={start.isoformat()}"
            f"&docdate_issued[max]={end.isoformat()}"
            "&items_per_page=200"
        )

    @staticmethod
    def cleanup_content(content):
        """Keep only the opinion body on detail pages."""
        try:
            document = lxml_html.fromstring(content)
        except (ValueError, TypeError):
            return content
        bodies = document.xpath("//div[contains(@class, 'field--name-body')]")
        if not bodies:
            return content
        return lxml_html.tostring(bodies[0], encoding="unicode")

    @override
    def _process_html(self) -> None:
        if self.html is None:
            return
        for row in self.html.xpath(
            "//tr[.//td[@headers='view-field-number-table-column']]"
        ):
            number_link = row.xpath(
                ".//td[@headers='view-field-number-table-column']//a"
            )
            if not number_link:
                continue
            number = number_link[0].text_content().strip()
            if not number.startswith("AGO"):
                logger.warning("Skipping non-formal opinion: %s", number)
                continue

            date_strings = row.xpath(".//time/@datetime")
            if not date_strings:
                continue
            summary = row.xpath(".//td[@headers='view-title-table-column']//a")
            hrefs = number_link[0].xpath("./@href")
            if not summary or not hrefs:
                continue

            self.cases.append(
                {
                    "name": f"Florida Attorney General Opinion {number}",
                    "docket": number,
                    "date": date_strings[0][:10],
                    "url": urljoin(self.url, hrefs[0]),
                    "summary": summary[0].text_content().strip(),
                    "status": "Published",
                }
            )

    async def _download_backwards(self, year: int) -> None:
        base = self._listing_url(date(year, 1, 1), date(year, 12, 31))
        self.url = base
        self.html = await super()._download()

        rows = self.html.xpath(
            "//tr[.//td[@headers='view-field-number-table-column']]"
        )
        if len(rows) >= 200:
            self.url = f"{base}&page=1"
            second_page = await super()._download()
            bodies = self.html.xpath("//tbody")
            if bodies:
                for row in second_page.xpath(
                    "//tr[.//td[@headers='view-field-number-table-column']]"
                ):
                    bodies[0].append(row)
            self.url = base

    @override
    def extract_from_text(self, scraped_text: str) -> dict:
        text = re.sub(r"\s+", " ", scraped_text[:20000])
        match = re.search(
            r"Sincerely,\s*(.+?)\s+Attorney General\b", text, re.I
        )
        if not match:
            return {}
        return {"OpinionCluster": {"judges": titlecase(match.group(1))}}
