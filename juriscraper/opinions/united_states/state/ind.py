"""
Scraper for Indiana Supreme Court
CourtID: ind
Court Short Name: Ind.
Auth: Jon Andersen <janderse@gmail.com>
Reviewer: mlr
History:
    2014-09-03: Created by Jon Andersen
    2025-07-09: Updated bt luism add new fields for lower court details and judge names
    2026-11-29: Added backscraper over the search API date filters
"""

from datetime import date, timedelta
from urllib.parse import urlencode

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    page_court_id = "9510"
    search_url = "https://public.courts.in.gov/Decisions/api/Search"
    # The search API returns at most this many rows, most recent first
    max_results = 251
    # Oldest opinion served by the search API
    first_opinion_date = date(2005, 6, 7)
    days_interval = 30

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.court_name = "Supreme Court"
        self.status = "Published"
        self.url = f"{self.search_url}?courtId={self.page_court_id}"
        self.should_have_results = True
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        """Process the HTML to extract case details.

        :return None
        """
        for case in self.html:
            lower_court, lower_court_number = self.parse_court_info(case)

            disposition = case["decision"]
            if disposition == "Opinion Issued":
                disposition = ""

            judge = ", ".join(
                self.clean_judge_name(v["judge"])
                for v in case["opinion"]["votes"]
            )

            per_curiam = case.get("opinion").get("perCuriam")
            author = (
                (
                    case["opinionText"]
                    .replace("in an opinion by ", "")
                    .replace(".", "")
                )
                if not per_curiam
                else ""
            )

            name = case["style"]
            if name.isupper():
                # records up to early 2017 have all caps names
                name = titlecase(name).replace("Idcs", "IDCS")

            self.cases.append(
                {
                    "name": name,
                    "docket": case["caseNumber"],
                    "date": case["date"],
                    "url": f"https://public.courts.in.gov/Decisions/{case['opinionUrl']}",
                    "disposition": disposition,
                    "lower_court": lower_court,
                    "lower_court_number": lower_court_number,
                    "judge": judge,
                    "author": author,
                    "per_curiam": case.get("opinion").get("perCuriam"),
                }
            )

    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Scrape the opinions filed in a date range

        Memorandum decisions are excluded by the API unless
        `showMemorandum=true` is sent, same as in the regular scrape

        :param dates: (start_date, end_date) tuple
        :return None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        params = {
            "courtId": self.page_court_id,
            "fromDate": start.strftime("%m/%d/%Y"),
            "toDate": end.strftime("%m/%d/%Y"),
        }
        self.url = f"{self.search_url}?{urlencode(params)}"
        self.html = await self._download()

        if len(self.html) >= self.max_results and start < end:
            # Results were truncated; split the range in halves
            middle = start + (end - start) // 2
            await self._download_backwards((start, middle))
            await self._download_backwards((middle + timedelta(days=1), end))
            return

        self._process_html()

    @staticmethod
    def clean_judge_name(name: str) -> str:
        """Cleans and formats a judge's name string.

        :param name: The name of the judge as a string.
        :return: A cleaned and formatted version of the judge's name.
        """

        parts = name.split(", ")
        if len(parts) < 2:
            return parts[0]

        result = parts[0]
        if "SR" in parts[1]:
            result += " SR"
        elif len(parts) > 2:
            result += f" {parts[2]}"

        return result

    def parse_court_info(self, case):
        """Extract the lower court name and number from case data

        :param case: case row json to parse
        :return: lower court data
        """
        excluded = {self.court_name}
        if self.court_name == "Court of Appeals":
            excluded.add("Supreme Court")

        # Filter out excluded courts
        courts = [
            c for c in case.get("courts", []) if c.get("name") not in excluded
        ]
        if not courts:
            return "", ""

        # Pick the court with the largest ID
        target = max(courts, key=lambda c: c.get("id", 0))
        name = target.get("name", "")
        number = target.get("number", "")

        # Normalize specific court names
        normalization = {
            "Court of Appeals": "Indiana Court of Appeals",
            "Tax Court": "Indiana Tax Court",
        }
        return normalization.get(name, name), number
