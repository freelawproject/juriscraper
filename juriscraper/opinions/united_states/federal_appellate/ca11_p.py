# Editor: mlr
# Maintenance log
#    Date     | Issue
# 2013-01-28  | InsanityException due to the court adding busted share links.
# 2014-07-02  | New website required rewrite.
# 2025-08-26  | Updated to use OpinionSiteLinear and added extract_from_text.
# 2026-11-29  | Backscraper takes a date range.

import re
from datetime import date, datetime

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import clean_string
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The listing holds every opinion, most recent first, in pages of
    # `page_size` rows reached through the `begin` offset
    listing_url = "https://media.ca11.uscourts.gov/opinions/pub/logname.php"
    page_size = 20
    first_opinion_date = date(1994, 12, 1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = self.listing_url
        self.make_backscrape_iterable(kwargs)
        self.should_have_results = True
        self.status = "Published"

    @override
    def _process_html(self) -> None:
        if self.html is None:
            return
        rows = self.html.xpath("//tr")
        for row in rows:
            # Extract values from each <td> in the row
            tds = row.xpath("td")
            if len(tds) < 5:
                continue  # Skip rows that don't have enough columns

            name = tds[0].xpath("a//text()")[0]
            url = tds[0].xpath("a/@href")[0]
            docket = tds[1].xpath(".//text()")[0]
            lower_court_docket = tds[2].xpath(".//text()")[0]
            nature = tds[3].xpath(".//text()")[0]
            date = tds[4].xpath(".//text()")[0]

            s = clean_string(date)
            if s == "00-00-0000" and "begin=21160" in self.url:
                s = "12-13-2006"
            date_cleaned = clean_string(s)

            self.cases.append(
                {
                    "name": clean_string(name),
                    "url": url,
                    "date": date_cleaned,
                    "docket": clean_string(docket),
                    "lower_court_number": lower_court_docket,
                    "nature_of_suit": clean_string(nature),
                }
            )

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
              | Petitions?\s+for\s+Review\s+of\s+(?:a\s+)?Decision\s+of\s+the\s+
            )
            (?P<lower_court>[^.]+?)
            (?=\s*(?:\.|Nos?\.|USC|D.C.))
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

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Build a single (start, end) date tuple

        The listing can't be queried by date, so a single element is used
        to look for the first page of the range only once

        :param kwargs: may contain `backscrape_start` and `backscrape_end`
            in "%Y/%m/%d" format. Defaults to the whole listing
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
        self.back_scrape_iterable = [(start, end)]

    @staticmethod
    def parse_date(date_str: str) -> date | None:
        """Parse the listing's date; some old rows have a "00-00-0000" date

        :param date_str: date in "%m-%d-%Y" format
        :return: the date, or None if it is not valid
        """
        try:
            return datetime.strptime(date_str, "%m-%d-%Y").date()
        except ValueError:
            return None

    async def _download_page(self, page: int) -> list[dict]:
        """Download a page of the listing

        :param page: page index, starting from 0
        :return: the cases on that page
        """
        self.url = f"{self.listing_url}?begin={page * self.page_size}"
        self.html = await self._download()
        count = len(self.cases)
        self._process_html()
        cases = self.cases[count:]
        del self.cases[count:]
        return cases

    async def _is_at_or_past(self, page: int, target: date) -> bool:
        """Check if a page has reached opinions filed on or before a date

        :param page: page index
        :param target: the date
        :return: True if the oldest opinion of the page was filed on or
            before the date, or if the page is past the end of the listing
        """
        dates = [
            d
            for case in await self._download_page(page)
            if (d := self.parse_date(case["date"]))
        ]
        return not dates or min(dates) <= target

    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Collect the opinions filed in a date range

        Looks for the first page that reaches the end date with a binary
        search, and then walks the listing until the start date

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)

        high = 1
        while not await self._is_at_or_past(high, end):
            high *= 2
        low = high // 2
        while low < high:
            middle = (low + high) // 2
            if await self._is_at_or_past(middle, end):
                high = middle
            else:
                low = middle + 1

        # the listing is not strictly sorted; start a page earlier
        page = max(low - 1, 0)
        while True:
            cases = await self._download_page(page)
            page_dates = [self.parse_date(case["date"]) for case in cases]
            self.cases.extend(
                case
                for case, filed in zip(cases, page_dates)
                if filed and start <= filed <= end
            )
            valid_dates = [d for d in page_dates if d]
            if not cases or (valid_dates and max(valid_dates) < start):
                break
            page += 1
