"""
Scraper for Massachusetts Appeals Court Rule 23.0 (formerly Rule 1:28)
CourtID: massappct
Court Short Name: Mass App Ct
Author: William Palin
Court Contact: SJCReporter@sjc.state.ma.us (617) 557-1030
Reviewer:
Date: 2020-02-27
"""

import re
from datetime import date, timedelta
from urllib.parse import urlencode

from typing_extensions import override

from juriscraper.lib.exceptions import ParsingException
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.case_date = date.today()
        self.backwards_days = 14
        self.base = "https://128archive.com"
        self.url = self.make_url()
        self.court_id = self.__module__
        self.expected_content_types = ["text"]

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
            ("PageSize", "100"),
        )
        return f"{self.base}/?{urlencode(self.parameters)}"

    @override
    def _process_html(self) -> None:
        """Read labeled fields from both legacy div and current li results."""
        if self.html is None:
            raise ParsingException(f"{self.court_id}: missing results page")

        for row in self.html.xpath("//*[@data-rowtype]"):
            # The old layout has a third, empty column after each value.
            fields = {
                label.text_content().strip(): value.text_content().strip()
                for label, value, *_ in row.xpath(
                    "./div[div[2] and not(.//a)]"
                )
            }
            path = row.xpath(
                ".//a[contains(@href, '/DownloadDisposition/')]/@href"
            )[0]
            self.cases.append(
                {
                    "date": fields["Release Date"],
                    "docket": fields["Docket Number"],
                    "name": titlecase(fields["Case Name"]),
                    "url": path,
                    "status": "Unpublished",
                }
            )

        if not self.cases and re.search(
            r"SHOWING RESULTS:\s*[1-9]\d*\s+of\b", self.html.text_content()
        ):
            raise ParsingException(
                f"{self.court_id}: 128archive lists results but no rows were parsed"
            )
