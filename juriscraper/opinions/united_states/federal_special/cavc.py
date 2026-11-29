"""Scraper for the United States Court of Appeals for Veterans Claims
CourtID: cavc
Court Short Name: Vet. App.
History:
 - 2012-06-07: Created by Brian Carver
 - 2014-08-06: Updated by mlr.
 - 2023-01-23: Update by William Palin
 - 2026-11-29: Add backscraper
"""

import datetime
import re
from datetime import date

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The opinions page lists every opinion since 2000 in a single document
    first_opinion_date = date(2000, 1, 1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.url = "http://www.uscourts.cavc.gov/opinions.php"
        self.court_id = self.__module__
        self.last_month = date.today() - datetime.timedelta(weeks=4)
        self.end_date = date.today()
        self.status = "Published"
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        """Process the CAVC website and collect new opinions

        :return: None
        """
        if self.test_mode_enabled():
            self.last_month = datetime.datetime(2022, 12, 27).date()
        html = self.html
        if html is None:
            return
        # Rows are sorted by date, most recent first, across all years
        cases = html.xpath(".//tbody/tr/td/a/parent::td/parent::tr")
        for case in cases:
            try:
                _, date = case.xpath(".//td/text()")
                clean_date = datetime.datetime.strptime(date, "%d%b%y")
                if clean_date.date() > self.end_date:
                    continue
                if self.last_month > clean_date.date():
                    break
                self.cases.append(
                    {
                        "url": case.xpath(".//a/@href")[0],
                        "date": clean_date.strftime("%m/%d/%Y"),
                        "docket": case.xpath(".//a/text()")[0],
                        "name": "Case name extracted from text",
                    }
                )
            except ValueError:
                # The table has a malformed row
                continue

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Build a single (start, end) date tuple

        The source has all the opinions in a single page, so a single
        element is used to download it only once

        :param kwargs: may contain `backscrape_start` and `backscrape_end`
            in "%Y/%m/%d" format. Defaults to all the available opinions
        :return: None; sets self.back_scrape_iterable in place
        """
        start = kwargs.get("backscrape_start")
        end = kwargs.get("backscrape_end")

        start = (
            datetime.datetime.strptime(start, "%Y/%m/%d").date()
            if start
            else self.first_opinion_date
        )
        end = (
            datetime.datetime.strptime(end, "%Y/%m/%d").date()
            if end
            else date.today()
        )
        self.back_scrape_iterable = [(start, end)]

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Collect the opinions filed in the date range

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        self.last_month, self.end_date = dates
        logger.info("Backscraping for range %s %s", *dates)
        self.html = await self._download()
        self._process_html()

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Can we extract the case name and clean it up?

        This method is a bit ... ugly.  Mostly due to bad PDFs that occur
        not often. This means weird whitespacing that makes this the most
        efficient method for name extraction

        :param scraped_text: The content of the document downloaded
        :return: Metadata to be added to the case
        """
        keepers = []
        start = False
        for row in scraped_text.split("\n"):
            check_row = re.sub(r"\s", "", row.upper())
            if re.findall(r"NOS?\.?\d+-\d+", check_row):
                start = True
                continue
            if not start:
                continue
            if "SECRETARY" in row.upper() or "VETERANS AFFAIRS" in row.upper():
                break
            if "Before" in row:
                break
            if not row.strip():
                continue
            if "JR" not in row:
                keepers.append(row.split(",", 1)[0].strip())
            else:
                keepers.append(row[: row.index("JR.") + 3].strip())
        case_name = titlecase(" ".join(keepers))
        metadata: ExtractedMetaData = {
            "OpinionCluster": {
                "case_name": case_name,
            },
        }
        return metadata
