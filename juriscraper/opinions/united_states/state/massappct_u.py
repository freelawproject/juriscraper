"""
Scraper for Massachusetts Appeals Court Rule 23.0 (formerly Rule 1:28)
CourtID: massappct
Court Short Name: Mass App Ct
Author: William Palin
Court Contact: SJCReporter@sjc.state.ma.us (617) 557-1030
Reviewer:
Date: 2020-02-27
History:
 - 2026-11-29: Updated row parsing to the current markup; added backscraper
"""

from datetime import date, timedelta
from urllib.parse import urlencode

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # oldest release date available in 128archive.com
    first_opinion_date = date(2008, 2, 25)
    days_interval = 30
    # the search returns every result in a single page up to this size;
    # a month has around 150 dispositions
    page_size = 1000

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.case_date = date.today()
        self.backwards_days = 14
        self.base = "https://128archive.com"
        self.url = self.make_url()
        self.court_id = self.__module__
        self.expected_content_types = ["text"]
        self.make_backscrape_iterable(kwargs)

    def make_url(self) -> str:
        """Build the urls to query

        :return: The url parameters (encoded)
        """
        start_date = self.case_date - timedelta(days=self.backwards_days)
        first_date = start_date.strftime("%m/%d/%Y")
        end_date = self.case_date.strftime("%m/%d/%Y")
        self.parameters = (
            ("Action", "search"),
            ("DocketNumber", ""),
            ("PartyName", ""),
            ("ReleaseDateFrom", first_date),
            ("ReleaseDateTo", end_date),
            ("Keywords", ""),
            (
                "SortColumnName",
                [
                    "Release Date Descending Order",
                    "Release Date Descending Order",
                ],
            ),
            ("SortOrder", ""),
            ("CurrentPageNo", "1"),
            ("Pages", "1"),
            ("PageSize", str(self.page_size)),
        )
        return f"{self.base}/?{urlencode(self.parameters)}"

    @override
    def _process_html(self) -> None:
        """Process the data

        :return: None
        """
        html = self.html
        if html is None:
            return

        rows = html.xpath("//li[@data-rowtype]")
        if len(rows) >= self.page_size:
            logger.error(
                "massappct_u: got %s rows, results may be truncated. "
                "Use a smaller date range",
                len(rows),
            )

        for row in rows:
            name, docket, release_date = row.xpath(
                ".//div[@class='col-md-9 font-bold']/text()"
            )
            path = row.xpath(".//div/div/a/@href")[0]
            self.cases.append(
                {
                    "date": release_date.strip(),
                    "docket": docket.strip(),
                    "name": titlecase(name.strip()),
                    "url": path,
                    "status": "Unpublished",
                }
            )

    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Query the release date range and parse the results

        :param dates: (start, end) date tuple
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        self.case_date = end
        self.backwards_days = (end - start).days
        self.url = self.make_url()
        self.html = await self._download()
        self._process_html()
