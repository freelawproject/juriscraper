# Scraper for the United States Court of International Trade
# CourtID: cit
# Court Short Name: Ct. Int'l Trade
# Neutral Citation Format: Ct. Int'l Trade No. 12-1

import time
from datetime import date

from lxml import html
from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.OpinionSite import OpinionSite


class Site(OpinionSite):
    # Each year has its own page, going back to 1999; but the tables before
    # 2010 have fewer columns and the row getters do not support them
    first_opinion_date = date(2010, 1, 1)
    days_interval = 365
    year_url = "https://www.cit.uscourts.gov/content/slip-opinions-{}"
    # Some year pages live under a different path
    other_year_url = "https://www.cit.uscourts.gov/slip-opinions-{}"
    other_url_years = (2019, 2020)
    date_formats = ("%m/%d/%Y", "%m/%d/%y")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.url = "http://www.cit.uscourts.gov/SlipOpinions/index.html"
        self.court_id = self.__module__
        self.base = '//tr[../tr/th[contains(., "Caption")]]'
        self.should_have_results = True
        self.make_backscrape_iterable(kwargs)

    def _get_download_urls(self):
        return list(self.html.xpath(f"{self.base}/td[1]/a/@href"))

    def _get_citations(self):
        neutral_citations = []
        for t in self.html.xpath(f"{self.base}/td[1]/a/text()"):
            year, item_number = t.split("-")
            neutral_citations.append(f"20{year} CIT {item_number}")
        return neutral_citations

    def _get_case_names(self):
        # Exclude confidential rows by ensuring there is a sibling row that
        # contains an anchor (which confidential cases do not)
        case_names = []
        path = f"{self.base}/td[2][../td/a]"
        for e in self.html.xpath(path):
            text = e.text_content().strip()
            case_name = text.split("\n")[0]
            case_names.append(case_name)
        return case_names

    def _get_precedential_statuses(self):
        statuses = []
        for e in self.html.xpath(f"{self.base}/td[2][../td/a]"):
            s = (
                html.tostring(e, method="text", encoding="unicode")
                .lower()
                .strip()
            )
            if "errata" in s:
                statuses.append("Errata")
            else:
                statuses.append("Published")
        return statuses

    def _get_case_dates(self):
        # This does not capture the release dates for the errata documents.
        # The errata release date is listed in column 2. This will use the
        # original release date instead.
        dates = [
            self.parse_date(date_string)
            for date_string in self.html.xpath(
                f"{self.base}/td[3][../td/a]//text()"
            )
        ]
        return [d for d in dates if d]

    def parse_date(self, date_string: str) -> date | None:
        """Parse a date from the "Date" column

        :param date_string: the cell's text
        :return: the date, or None if the text is not a date
        """
        for date_format in self.date_formats:
            try:
                return date.fromtimestamp(
                    time.mktime(
                        time.strptime(date_string.strip(), date_format)
                    )
                )
            except ValueError:
                # Try the next format
                continue
        return None

    def _get_docket_numbers(self):
        return [
            html.tostring(e, method="text", encoding="unicode").strip()
            for e in self.html.xpath(f"{self.base}/td[4][../td/a]")
        ]

    def _get_judges(self):
        judges = []
        for e in self.html.xpath(f"{self.base}/td[5][../td/a]"):
            s = html.tostring(e, method="text", encoding="unicode")
            judges.append(s)
        return judges

    def _get_nature_of_suit(self):
        return list(self.html.xpath(f"{self.base}/td[6][../td/a]/text()"))

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Split the backscrape range by year, since each year has its own
        page

        :param kwargs: may contain `backscrape_start` and `backscrape_end`
            in "%Y/%m/%d" format
        :return: None; sets self.back_scrape_iterable in place
        """
        super().make_backscrape_iterable(kwargs)
        if not self.back_scrape_iterable:
            return

        start = self.back_scrape_iterable[0][0]
        end = self.back_scrape_iterable[-1][1]
        self.back_scrape_iterable = [
            (max(start, date(year, 1, 1)), min(end, date(year, 12, 31)))
            for year in range(start.year, end.year + 1)
        ]

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Download a year's page and keep the rows inside the date range

        :param dates: (start, end) dates, both in the same year
        :return: None
        """
        start, end = dates
        if start.year in self.other_url_years:
            self.url = self.other_year_url.format(start.year)
        else:
            self.url = self.year_url.format(start.year)

        logger.info("Backscraping %s for range %s %s", self.url, start, end)
        page = await self._download()
        if page is None:
            return

        # Drop the rows outside of the range, so the row getters can be reused
        for row in page.xpath(f"{self.base}[td]"):
            cells = row.xpath("td[3]")
            row_date = (
                self.parse_date(cells[0].text_content()) if cells else None
            )
            if not row_date or not start <= row_date <= end:
                row.getparent().remove(row)

        self.html = page
