"""
CourtID: cadc
Court Short Name: Court of Appeals of the District of Columbia
Author: mlissner
History:
    2014-07-31, mlissner: commited first version
    2024-12-31, grossir: Implemented new site
    2025-08-26, lmanzur: Updated added extract_from_text.
    2026-11-29: Added backscraper over the monthly listings
"""

import re
from calendar import monthrange
from datetime import date, datetime, timedelta

from typing_extensions import override

from juriscraper.AbstractSite import MissingRequestResponseException, logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # first month with documents in the `bydate/{year}/{month}` listings
    first_opinion_date = date(1997, 9, 1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        # https://media.cadc.uscourts.gov/opinions/
        self.url = "https://media.cadc.uscourts.gov/opinions/bydate/recent"
        self.status = "Published"
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        html = self.html
        if html is None:
            raise MissingRequestResponseException
        # older opinions are .txt files
        link_xpath = "a[contains(@href, '/docs/')]"
        for row in html.xpath(f"//div[div[div[div[{link_xpath}]]]]"):
            self.cases.append(
                {
                    "url": row.xpath(f".//{link_xpath}/@href")[0],
                    "docket": row.xpath(f".//{link_xpath}/text()")[0],
                    "name": row.xpath("div[2]/div/div/text()")[0],
                    "date": row.xpath(".//span/text()")[-1],
                }
            )

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Build (start, end) date tuples, one per calendar month

        The site lists the documents of a single month in each page

        :param kwargs: may contain `backscrape_start` and `backscrape_end`
            in "%Y/%m/%d" format
        :return: None; sets self.back_scrape_iterable in place
        """
        start = kwargs.get("backscrape_start")
        end = kwargs.get("backscrape_end")

        start = (
            datetime.strptime(start, "%Y/%m/%d").date()
            if start
            else self.first_opinion_date
        )
        end = (
            datetime.strptime(end, "%Y/%m/%d").date() if end else date.today()
        )

        self.back_scrape_iterable = []
        while start <= end:
            month_end = start.replace(
                day=monthrange(start.year, start.month)[1]
            )
            self.back_scrape_iterable.append((start, min(month_end, end)))
            start = month_end + timedelta(days=1)

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Get the documents of a month, and keep the ones inside the range

        :param dates: (start, end) tuple, both inclusive and in the same month
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        self.url = self.url.replace("recent", f"{start.year}/{start.month}")
        self.html = await self._download()
        self._process_html()
        self.cases = [
            case
            for case in self.cases
            if start
            <= datetime.strptime(case["date"], "%m/%d/%Y").date()
            <= end
        ]

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract lower court from the scraped text.

        :param scraped_text: The text to extract from.
        :return: A dictionary with the metadata.
        """

        pattern = re.compile(
            r"""
            (?:
               (?:On\s+)?Appeals?\s+from\s+the\s+
              | (?:On\s+)?Petitions?\s+for\s+Review\s+of\s+(?:a\s+)?(?:Final\s+)?Action\s+of\s+the\s+
            )
            (?P<lower_court>[^.]+?)
            (?=\s*(?:\.|\(|Nos?\.|USC|D.C.|\n\s*\n))
            """,
            re.X | re.IGNORECASE,
        )

        lower_court = ""
        if match := pattern.search(scraped_text):
            lower_court = re.sub(
                r"\s+", " ", match.group("lower_court")
            ).strip()

        if lower_court:
            return {
                "Docket": {
                    "appeal_from_str": titlecase(lower_court),
                }
            }

        return {}
