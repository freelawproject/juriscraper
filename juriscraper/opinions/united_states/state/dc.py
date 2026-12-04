"""Scraper for the D.C. Court of Appeals
CourtID: dc
Court Short Name: D.C.
Author: V. David Zvenyach
Date created:2014-02-21
History:
    - 2025-08-29: Update to OpinionSiteLinear and added extract_from_text method to get lower court info, Luis Manzur
    - 2026-03-02: Update url, Luis Manzur
    - 2026-11-29: Add backscraper using the date range filter
"""

import re
from datetime import date

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    first_opinion_date = date(1998, 8, 6)
    days_interval = 30

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = "https://www.dccourts.gov/court-of-appeals/opinions-and-memorandum-of-judgments"
        qualifier_no_opinions = (
            'not(contains(td[2]/span/text(), "NO OPINIONS"))'
        )
        # older documents have a ".PDF" extension
        qualifier_has_pdf_link = (
            'contains(translate(.//td[1]/a/@href, "PDF", "pdf"), ".pdf")'
        )
        self.base_path = f"//table//tr[{qualifier_no_opinions} and {qualifier_has_pdf_link}]"
        self.should_have_results = True
        self.status = "Published"

        self.needs_special_headers = True
        self.request["headers"]["User-Agent"] = self.chrome_user_agent
        self.make_backscrape_iterable(kwargs)

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Download and parse all the pages of the date range search

        Many of the older rows are listed without a link to the document,
        and are skipped, same as in the regular scraper

        :param dates: (start, end) date tuple
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        base_url = (
            f"{self.url.split('?')[0]}?search="
            f"&date={start.strftime('%m/%d/%Y')}"
            f"&date_range={end.strftime('%m/%d/%Y')}&type=All"
        )
        page = 0
        while True:
            self.url = f"{base_url}&page={page}"
            html = await self._download()
            if html is None:
                break
            self.html = html
            self._process_html()

            next_page_xpath = "//li[contains(@class, 'pager__item--next')]/a"
            if not html.xpath(next_page_xpath):
                break
            page += 1

    @override
    def _process_html(self) -> None:
        """Process the html and extract out the opinions

        :return: None
        """
        html = self.html
        if html is None:
            return

        for row in html.xpath(self.base_path):
            docket = row.xpath("./td[1]/a/text()")[0].strip()
            url = row.xpath("./td[1]/a/@href")[0].strip()
            name = row.xpath("./td[2]/text()")[0].strip()
            date = row.xpath("./td[3]/text()")[0].strip()
            disposition = "".join(row.xpath("./td[4]//text()")).strip()
            judge = "".join(row.xpath("./td[5]//text()")).strip()

            # "Per Curiam" appears in the Judge column instead of an author
            per_curiam = "per curiam" in judge.lower()
            if per_curiam:
                judge = ""

            self.cases.append(
                {
                    "name": name,
                    "date": date,
                    "docket": docket,
                    "url": url,
                    "disposition": disposition,
                    "judge": judge,
                    "per_curiam": per_curiam,
                }
            )

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract lower court from the scraped text.

        :param scraped_text: The text to extract from.
        :return: A dictionary with the metadata.
        """

        court_and_docket_pattern = re.compile(
            r"""
            (?:
               Appeals?\s+from\s+the\s+
               | On\s+Report\s+and\s+Recommendation\s+of\s+the\s+
               | On\s+Petition\s+for\s+Review\s+of\s+a\s+Decision(?:\s*\n*\s*|\s+)of\s+the\s+
               | On\s+Certified\s+Question\s+from\s+the\s+
               | On\s+Petition\s+for\s+Review\s+of\s+an\s+Order\s+of\s+the\s+
            )
            (.*?)
            \s*\n*\s*\(([^)]+)\)
            """,
            re.X | re.DOTALL | re.MULTILINE | re.IGNORECASE,
        )

        match = court_and_docket_pattern.search(scraped_text)
        if match:
            lower_court = re.sub(r"\s+", " ", match.group(1)).strip()
            lower_court_number = match.group(2).strip()

            return {
                "Docket": {
                    "appeal_from_str": lower_court,
                },
                "OriginatingCourtInformation": {
                    "docket_number": lower_court_number,
                },
            }

        return {}
