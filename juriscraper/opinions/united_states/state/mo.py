"""Scraper for Missouri
CourtID: mo
Court Short Name: MO
Author: Ben Cassedy
Date created: 04/27/2014
History:
 - 2026-11-29: add backscraper over the yearly opinion listings
"""

import asyncio
from datetime import date, datetime

from httpx import HTTPError
from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The opinions page lists every hand down date of a year, for each court.
    # 1997 is the oldest year available in the page's year selector
    first_opinion_date = date(1997, 1, 1)
    days_interval = 365
    backscrape_retries = 10

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.court = "Supreme"
        self.url = self.build_url()
        self.status = "Published"
        self.make_backscrape_iterable(kwargs)

    def build_url(self, year: int | None = None) -> str:
        """Build the URL of the opinions listing of a year for this court

        :param year: year to list; defaults to the current year
        :return: the URL
        """
        year = year or date.today().year
        return f"https://www.courts.mo.gov/page.jsp?id=12086&dist=Opinions%20{self.court}&date=all&year={year}#all"

    @override
    def _process_html(self) -> None:
        for row in self.html.xpath("//div[@class='margin-bottom-15']"):
            date = row.xpath(".//input")[0].value
            for opinion in row.xpath(".//div[@class='list-group-item-text']"):
                links = opinion.xpath("a")
                all_text = opinion.xpath(".//text()")
                case_metadata = [t.strip() for t in all_text if t.strip()]
                if len(links) == 2 and len(case_metadata) == 7:
                    docket, _, name, _, author, _, vote = case_metadata
                elif len(links) == 1 and len(case_metadata) == 6:
                    # opinions without an "Overview/Summary" link
                    docket, name, _, author, _, vote = case_metadata
                else:
                    continue
                url = links[-1].get("href")
                self.cases.append(
                    {
                        "name": name,
                        "docket": docket[:-1],
                        "url": url,
                        "date": date,
                        "disposition": vote.split(".")[0].strip(),
                        "author": author,
                        "judge": vote.partition(".")[2].strip(),
                    }
                )

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Split the backscrape date range into one (start, end) tuple
        per calendar year, since the source lists opinions by year

        :param kwargs: may contain `backscrape_start` and `backscrape_end`
            in "%Y/%m/%d" format
        :return: None; sets self.back_scrape_iterable in place
        """
        super().make_backscrape_iterable(kwargs)
        date_ranges = self.back_scrape_iterable
        if not date_ranges:
            return
        start, end = date_ranges[0][0], date_ranges[-1][1]
        self.back_scrape_iterable = [
            (max(start, date(year, 1, 1)), min(end, date(year, 12, 31)))
            for year in range(start.year, end.year + 1)
        ]

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Download the listing of the year of the date range, and keep
        the opinions filed inside the range

        The source returns sporadic HTTP 500 responses, which persist for
        the cookie session that got them. So, the request is retried a few
        times with clean cookies before giving up

        :param dates: (start, end) date tuple, both in the same year
        :return: None; sets self.cases in place
        """
        start, end = dates
        self.url = self.build_url(start.year)
        for attempt in range(self.backscrape_retries):
            try:
                self.html = await self._download()
                break
            except HTTPError:
                if attempt + 1 == self.backscrape_retries:
                    raise
                logger.info("Request to %s failed, retrying", self.url)
                self.request["session"].cookies.clear()
                await asyncio.sleep(1)
        self._process_html()
        self.cases = [
            case
            for case in self.cases
            if start
            <= datetime.strptime(case["date"], "%m/%d/%Y").date()
            <= end
        ]
