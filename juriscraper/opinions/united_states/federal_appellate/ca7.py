# Scraper for the United States Court of Appeals for the Seventh Circuit
# CourtID: ca7
# Court Short Name: 7th Cir.

import re
from datetime import date, datetime
from urllib.parse import urlencode, urljoin

import feedparser
import httpx
from typing_extensions import override

from juriscraper.AbstractSite import (
    MissingRequestResponseException,
    UnexpectedRequestResponseException,
    logger,
)
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    base_url = "https://media.ca7.uscourts.gov/cgi-bin/OpinionsWeb/processWebInputExternal.pl"
    # oldest document returned by the court's search
    first_opinion_date = datetime(1999, 10, 28)
    days_interval = 30

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.url = "https://media.ca7.uscourts.gov/cgi-bin/OpinionsWeb/processWebInputExternal.pl?Time=month&startDate=&endDate=&Author=any&AuthorName=&Case=any&CaseYear=&CaseNum=&Rubmit=RssRecent&RssJudgeName=Sykes&OpsOnly=yes"
        self.should_have_results = True
        self.court_id = self.__module__
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        if self.test_mode_enabled():
            self.year = 2022
        if self.request["response"] is None:
            raise MissingRequestResponseException
        if not isinstance(self.request["response"], httpx.Response):
            raise UnexpectedRequestResponseException
        feed = feedparser.parse(self.request["response"].content)
        for item in feed["entries"]:
            if item.get("published_parsed", None) is None:
                logger.warning("Skipping item with no published date")
                continue
            parts = item["summary"].split()
            docket = parts[parts.index("case#") + 1]
            name = item["summary"].split(docket)[1].split("(")[0]
            author = item["summary"].split("{")[1].split("}")[0]
            self.cases.append(
                self.build_case(
                    item["link"],
                    docket,
                    item["published"],
                    name,
                    "Published",
                    author,
                )
            )

    @staticmethod
    def build_case(
        url: str, docket: str, date: str, name: str, status: str, author: str
    ) -> dict:
        """Build a case dictionary, shared by the RSS scraper and backscraper

        :param url: link to the opinion PDF
        :param docket: the docket number
        :param date: the date filed
        :param name: the case name
        :param status: the precedential status
        :param author: the author's last name, or "PerCuriam"
        :return: a case dictionary
        """
        per_curiam = False
        if "curiam" in author.lower():
            per_curiam = True
            author = ""

        return {
            "url": url,
            "docket": docket,
            "date": date,
            "name": name,
            "status": status,
            "judge": author,
            "author": author,
            "per_curiam": per_curiam,
        }

    def _process_search_html(self) -> None:
        """Parse the results table of the court's date range search

        Unlike the RSS feed, it lists documents of any date, and
        nonprecedential dispositions when queried with `OpsOnly=no`
        """
        html = self.html
        if html is None:
            raise MissingRequestResponseException

        seen = set()
        for row in html.xpath("//table[@id='results']/tbody/tr[td/a]"):
            url = urljoin(self.base_url, row.xpath("td[5]/a/@href")[0])

            # Concurrences and dissents are extra rows pointing to the same
            # document as the authoring judge's row; keep a single row for
            # each document, the author's
            # `Path=Y2018/D01-18/C:17-1628:J:Rovner:con:T:fnOp:N:2093443:S:0`
            document_id = url.split(":N:")[-1]
            if ":aut:" not in url or document_id in seen:
                continue
            seen.add(document_id)

            doc_type = row.xpath("string(td[5])")
            status = (
                "Unpublished"
                if "nonprecedential" in doc_type.lower()
                else "Published"
            )
            # the author cell may be like "Posner dissents"; "_" is used in
            # the URL when there is no author
            author = url.split(":J:")[-1].split(":")[0].strip("_")

            self.cases.append(
                self.build_case(
                    url,
                    row.xpath("string(td[1])").strip(),
                    row.xpath("string(td[4])").strip(),
                    row.xpath("string(td[2])").strip(),
                    status,
                    author,
                )
            )

    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Download opinions and nonprecedential dispositions filed in a
        date range, using the court's search form

        :param dates: (start_date, end_date) tuple
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        params = {
            "Time": "any",
            "startDate": start.strftime("%Y-%m-%d"),
            "endDate": end.strftime("%Y-%m-%d"),
            "Author": "any",
            "AuthorName": "",
            "Case": "any",
            "CaseYear": "",
            "CaseNum": "",
            "OpsOnly": "no",
            "Submit": "Submit",
        }
        self.url = f"{self.base_url}?{urlencode(params)}"
        self.html = await self._download()
        self._process_search_html()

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
           | (?:On\s+)?Petitions?\s+for\s+Review\s+of\s+(?:an\s+)?Orders?\s+of\s+the\s+
            )
            (?P<lower_court>[^.]+?)
            (?=\s*(?:\.|Nos?\.|USDC))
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
