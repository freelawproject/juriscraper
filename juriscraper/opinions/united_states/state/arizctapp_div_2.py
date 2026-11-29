"""
Scraper for Court of Appeals of Arizona, Division 2
CourtID: arizctapp_div_2
Court Short Name: arizctapp_div_2
Author: Andrei Chelaru
Reviewer: mlr
History:
    2014-07-23: Created by Andrei Chelaru
    2021-12-10: URL changed to recent opinions page, satsuki-chan
    2026-10-28: Updated for redesigned recent opinions page. See #2367
    2026-11-29: Added backscraper using the court's public cases API
"""

import json
import re
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

import httpx
from lxml.html import HtmlElement
from typing_extensions import override

from juriscraper.AbstractSite import (
    UnexpectedRequestResponseException,
    logger,
)
from juriscraper.lib.string_utils import titlecase
from juriscraper.opinions.united_states.state import ariz
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    extract_from_text = ariz.Site.extract_from_text
    # Documented at https://www.appeals2.az.gov/api-readme.md
    api_url = "https://www.appeals2.az.gov/api/cases"
    # Oldest opinion with a document in the API
    first_opinion_date = datetime(2002, 7, 30)
    # Every interval downloads the cases of the whole lookback window, so
    # use big intervals to make fewer and lighter requests
    days_interval = 365
    # The API filters by the date the appeal was filed, not by the date the
    # opinion was published. Over 99% of opinions are published within 5
    # years of the appeal's filing
    lookback_days = 5 * 365

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        # Feeling down and tired of of your regular life? Check out this website.
        self.url = "https://www.appeals2.az.gov/RecentOpinionsHTML.php"
        self.cases = []
        self.should_have_results = True
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        """Parse the recent opinions page, where each opinion is a card of
        labelled fields grouped under case-type headings.
        """
        if self.html is None:
            return

        cards = self.html.xpath(
            "//section[@id='allRecentOpinions']"
            "//div[contains(@class, 'gray-border-thick')]"
        )
        for card in cards:
            links = card.xpath(".//a[contains(@href, 'serveFile.php')]")
            title = self._field(card, "Case Title")
            date = self._field(card, "Opinion Filed")
            if not (links and title and date):
                logger.warning(
                    "%s: skipping opinion card missing a PDF link, "
                    "title or filed date: %r",
                    self.court_id,
                    title,
                )
                continue
            summary = card.xpath("string(./div[contains(@class, 'py-20')])")
            self.cases.append(
                {
                    "name": self._case_name(title),
                    "date": date,
                    "docket": links[0].text_content().strip(),
                    "url": links[0].get("href"),
                    "summary": " ".join(summary.split()),
                    "status": "Published",
                }
            )

    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Collect the opinions published in the date range from the API

        The API can only be filtered by the appeal's filing date, so request
        the cases filed up to `lookback_days` before the range and keep the
        opinions published inside it

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        params = {
            "from_date": start - timedelta(days=self.lookback_days),
            "to_date": end,
            # A single request streaming a JSON object per line. The paginated
            # mode needs around 50 requests for a range, which triggers the
            # API's rate limit
            "format": "ndjson",
        }
        url = f"{self.api_url}?{urlencode(params)}"
        logger.info("Now downloading case page at: %s", url)
        # Prevents the regular scraper from running in parse()
        self.downloader_executed = True
        await self._request_url_get(url)
        self._post_process_response()
        response = self.request["response"]
        if not isinstance(response, httpx.Response):
            raise UnexpectedRequestResponseException
        cases = [
            json.loads(line) for line in response.text.splitlines() if line
        ]
        self._process_api_cases(cases, start, end)

    def _process_api_cases(self, cases: list, start: date, end: date) -> None:
        """Parse the API cases, keeping opinions published in the range

        :param cases: the case objects returned by the API
        :param start: first published date to collect
        :param end: last published date to collect
        :return: None
        """
        for case in cases:
            published = case["published_date"]
            url = case["decision_document"]
            # Memorandum decisions and orders are not collected by the
            # regular scraper either
            if case["decision_type"] != "Opinion" or not (published and url):
                continue
            # "2017-08-16T00:00:00-07:00"
            published = published[:10]
            if not start <= date.fromisoformat(published) <= end:
                continue
            self.cases.append(
                {
                    "name": self._case_name(
                        " ".join(case["case_title"].split())
                    ),
                    "date": published,
                    "docket": case["case_number"],
                    "url": url,
                    "summary": " ".join(
                        (case["issues_summary"] or "").split()
                    ),
                    "status": "Published",
                }
            )

    @staticmethod
    def _case_name(title: str) -> str:
        """Title case an all caps case title.

        Titles are all caps except the "v." separator and "et al.", and
        titlecase only lowercases strings that are entirely uppercase, so
        each party is cased on its own. titlecase also lowercases a middle
        initial "V.", which would read as a second separator, so restore it.

        :param title: The raw case title, e.g. "JOHN DOE v. JANE V. ROE"
        :return: The title cased case name
        """
        parties = [
            re.sub(r"\bv\.", "V.", titlecase(party.upper()))
            for party in title.split(" v. ")
        ]
        return " v. ".join(parties)

    def _field(self, card: HtmlElement, label: str) -> str:
        """Return the value that follows a "Label: " heading in a card.

        :param card: The opinion card element
        :param label: The field's label, without the trailing colon
        :return: The field's text, or "" if the card has no such field
        """
        # Matching on the label rather than position survives the site
        # reordering fields
        return card.xpath(
            f"string(./div[p[starts-with(normalize-space(), '{label}')]]"
            "/text()[normalize-space()])"
        ).strip()
