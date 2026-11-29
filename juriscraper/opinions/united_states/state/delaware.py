"""Scraper for the Supreme Court of Delaware
CourtID: del

Creator: Andrei Chelaru
Reviewer: mlr
History:
 - 2026-11-29: add backscraper using the "Custom dates" filter
"""

import re
from datetime import date
from urllib.parse import urljoin

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The Supreme Court list has a few opinions for 1998 and 1999, and
    # regular coverage from 2000 onwards
    first_opinion_date = date(1998, 1, 1)
    days_interval = 30
    results_per_page = 100
    page_number_regex = re.compile(r"hdnpageno'\)\.value='(\d+)'")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.url = (
            "https://courts.delaware.gov/opinions/List.aspx?ag=supreme%20court"
        )
        # Note that we can't do the usual thing here because 'del' is a Python keyword.
        self.court_id = "juriscraper.opinions.united_states.state.del"
        self.should_have_results = True
        self.status = "Published"
        self.make_backscrape_iterable(kwargs)

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Download and parse all the pages of the "Custom dates" filter

        :param dates: (start, end) date tuple
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        # self.url is "...List.aspx?ag={court}" for this and child scrapers
        base_url = (
            f"{self.url.split('&')[0]}&period=date"
            f"&from={start.strftime('%m/%d/%Y')}"
            f"&to={end.strftime('%m/%d/%Y')}"
            f"&results={self.results_per_page}"
        )
        page = last_page = 1
        while page <= last_page:
            self.url = f"{base_url}&page={page}"
            html = await self._download()
            if html is None:
                break
            self.html = html
            self._process_html()

            # Requesting a page past the last one returns the first page
            # again, so get the last page number from the pager, if any
            page_numbers = self.page_number_regex.findall(
                " ".join(html.xpath("//button/@onclick"))
            )
            last_page = max([last_page, *map(int, page_numbers)])
            page += 1

    @override
    def _process_html(self) -> None:
        """Process the html and extract out the opinions

        :return: None
        """
        html = self.html
        if html is None:
            return
        for row in html.xpath("//table//tr[not(th)]"):
            case = {
                "name": row.xpath("td[1]/a/text()")[0].strip(),
                "date": row.xpath("td[2]/span/text()")[0].strip(),
                "docket": row.xpath("td[3]/span/text()")[0].strip(),
                "url": urljoin(
                    self.url, row.xpath("td[1]/a/@href")[0].strip()
                ),
                "judge": " ".join(row.xpath("td[6]/text()")).strip(),
                "per_curiam": False,
            }
            if "per curiam" in case["judge"].lower():
                case["judge"] = ""
                case["per_curiam"] = True

            self.cases.append(case)

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract lower court from the scraped text.

        :param scraped_text: The text to extract from.
        :return: A dictionary with the metadata.
        """

        cleaned_text = "\n".join(
            line.rsplit("§", 1)[-1] if "§" in line else line
            for line in scraped_text[:1500].splitlines()
        )

        pattern = re.compile(
            r"Court\s+Below[–—\-:]\s*(?:the\s+)?(?P<lower_court>.*?)\n\s*\n",
            re.X | re.IGNORECASE | re.DOTALL,
        )

        number_pattern = re.compile(
            r"Nos?\.:?\s*(?P<lower_court_number>\S{5,})(?:\s|\()",
            re.IGNORECASE,
        )

        result: ExtractedMetaData = {}

        if match := pattern.search(cleaned_text):
            lower_court = re.sub(
                r"\s+", " ", match.group("lower_court")
            ).strip()
            result["Docket"] = {"appeal_from_str": lower_court}

            if number_match := number_pattern.search(cleaned_text):
                lower_court_number = number_match.group(
                    "lower_court_number"
                ).strip()
                result["OriginatingCourtInformation"] = {
                    "docket_number": lower_court_number
                }

        return result
