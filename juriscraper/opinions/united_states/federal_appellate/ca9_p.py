"""
History:
    - 2014-08-05: Updated by mlr because it was not working, however, in middle
      of update, site appeared to change. At first there were about five
      columns in the table and scraper was failing. Soon, there were seven and
      the scraper started working without my fixing it. Very odd.
    - 2023-01-13: Update to use RSS Feed
    - 2025-08-27: Added extract_from_text and avoid duplicates.
    - 2026-05-29: Updated URL after site moved feeds under /decisions/.
    - 2026-11-29: Added backscraper over the listing's JSON API.
"""

import json
import re
from base64 import b64encode
from datetime import date, datetime, timedelta

import feedparser
from lxml.html import tostring
from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # JSON API behind the "Next" button of the court's listing. It returns
    # pages of 25 records, most recent first, and takes no date parameters;
    # but its cursor is a base64 encoded DynamoDB key which holds the filing
    # date, so a cursor can be built to start the listing at any date
    backscrape_url = (
        "https://f5jwsmd7tb.execute-api.us-west-2.amazonaws.com/dev/opinions"
    )
    backscrape_key = "opinions"
    first_opinion_date = date(2005, 1, 3)
    days_interval = 30

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = "https://www.ca9.uscourts.gov/decisions/opinions/index.xml"
        self.status = "Published"
        self.should_have_results = True
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        feed = feedparser.parse(tostring(self.html))
        for item in feed["entries"]:
            self._add_case(
                item["title"],
                item["link"],
                item["published"],
                item["link"].split("/")[-1][:-4],
            )

    def _add_case(
        self, name: str, url: str, date_filed: str, docket: str
    ) -> None:
        """Append a case to self.cases

        :param name: the case name, as published by the court
        :param url: the URL of the PDF
        :param date_filed: the filing date
        :param docket: the docket number
        :return: None
        """
        case = {
            "name": titlecase(name),
            "url": url,
            "date": date_filed,
            "status": self.status,
            "docket": docket,
        }
        # Avoid duplicates cases from source page
        if case not in self.cases:
            self.cases.append(case)

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Page through the listing API collecting the cases filed in the range

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        if end < self.first_opinion_date:
            logger.warning(
                "Range %s %s is older than the oldest record of the source: %s",
                start,
                end,
                self.first_opinion_date,
            )

        # The listing resumes right after the key in the cursor, so the key
        # of a nonexistent record of the day after `end` puts `end` on top
        key = {
            "deleted": "0",
            "publish": int(f"{end + timedelta(days=1):%Y%m%d}000000"),
            "pk_id": "0",
        }
        cursor = b64encode(json.dumps(key).encode()).decode()

        while cursor:
            self.url = f"{self.backscrape_url}?cursor={cursor}"
            page = await self._download()
            if not isinstance(page, dict):
                break

            for item in page[self.backscrape_key]:
                filed = datetime.strptime(item["short_date"], "%m/%d/%Y")
                if filed.date() < start:
                    return
                if filed.date() <= end:
                    self._add_case(
                        item["case_name"],
                        item["file_name"],
                        item["short_date"],
                        item["case_num"],
                    )

            cursor = page["pagination"].get("next_cursor")

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract lower court from the scraped text.

        :param scraped_text: The text to extract from.
        :return: A dictionary with the metadata.
        """
        pattern = re.compile(
            r"""
            (?:
               Appeals?\s+from\s+the\s+
              | On\s+Remand\s+from\s+the\s+
              | On\s+Petition\s+for\s+Review\s+of\s+an\s+Order\s+of\s+the\s+
            )
            (?P<lower_court>.+(?:\n.+)?)
            """,
            re.X,
        )

        lower_court = ""
        if match := pattern.search(scraped_text):
            lower_court = re.sub(
                r"\s+", " ", match.group("lower_court")
            ).strip()

        if lower_court:
            return {
                "Docket": {
                    "appeal_from_str": lower_court,
                }
            }

        return {}
