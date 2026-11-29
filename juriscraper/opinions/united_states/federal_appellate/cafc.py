"""Scraper for United States Court of Appeals for the Federal Circuit
CourtID: cafc
Court Short Name: U.S. Court of Appeals for the Federal Circuit
Author: Dave Voutila
Reviewer:
Type:
History:
    2016-05-10: Created by Dave Voutila, @voutilad
    2021-01-24: Item's title split fixed to extract opinions name, @satsuki-chan
    2025-08-26: Added extract_from_text, @lmanzur.
    2026-11-29: Added backscraper over the Opinions & Orders table
"""

import re
from datetime import date

import feedparser
import httpx
from lxml.html import fromstring
from typing_extensions import override

from juriscraper.AbstractSite import (
    MissingRequestResponseException,
    UnexpectedRequestResponseException,
    logger,
)
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The Opinions & Orders page holds a wpDataTables table that can be
    # filtered by release date. The table endpoint requires a nonce that is
    # embedded in the page
    base_url = "https://www.cafc.uscourts.gov"
    backscrape_page = f"{base_url}/home/case-information/opinions-orders/"
    backscrape_url = (
        f"{base_url}/wp-admin/admin-ajax.php?action=get_wdtable&table_id=1"
    )
    backscrape_columns = [
        "Release_Date",
        "Appeal_Number",
        "Origin",
        "Document_Type",
        "Case_Name",
        "Status",
        "File_Path",
    ]
    # oldest release date in the table
    first_opinion_date = date(2004, 10, 1)
    days_interval = 30

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("verify", False)
        super().__init__(*args, **kwargs)
        self.url = "https://cafc.uscourts.gov/category/opinion-order/feed/"
        self.court_id = self.__module__
        self.needs_special_headers = True
        self.request.update(
            {
                "headers": {"User-Agent": self.chrome_user_agent},
            }
        )
        self.should_have_results = True
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        """Process the RSS feed.

        Iterate over each item in the RSS feed to extract out
        the date, case name, docket number, and status and pdf URL.
        Return: None
        """
        if self.request["response"] is None:
            raise MissingRequestResponseException
        if not isinstance(self.request["response"], httpx.Response):
            raise UnexpectedRequestResponseException
        feed = feedparser.parse(self.request["response"].content)
        for item in feed["entries"]:
            value = item["content"][0]["value"]
            docket, title = item["title"].split(" [")[0].split(": ", 1)
            slug = fromstring(value).xpath(".//a/@href")[0]
            self.cases.append(
                {
                    "date": item["published"],
                    "docket": docket,
                    "url": f"https://cafc.uscourts.gov{slug}",
                    "name": titlecase(title),
                    "status": self._get_status(item["title"].lower()),
                }
            )

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Get the documents released in a date range

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)

        self.url = self.backscrape_page
        html = await self._download()
        if html is None:
            raise MissingRequestResponseException
        nonce = html.xpath(
            "//input[@id='wdtNonceFrontendServerSide_1']/@value"
        )[0]

        self.url = self.backscrape_url
        self.method = "POST"
        self.parameters = {
            "draw": "1",
            "start": "0",
            "length": "-1",
            "order[0][column]": "0",
            "order[0][dir]": "asc",
            "wdtNonce": nonce,
        }
        for index, name in enumerate(self.backscrape_columns):
            self.parameters[f"columns[{index}][data]"] = str(index)
            self.parameters[f"columns[{index}][name]"] = name
            self.parameters[f"columns[{index}][searchable]"] = "true"
        self.parameters["columns[0][search][value]"] = (
            f"{start.strftime('%m/%d/%Y')}|{end.strftime('%m/%d/%Y')}"
        )

        await self._download()
        response = self.request["response"]
        if not isinstance(response, httpx.Response):
            raise UnexpectedRequestResponseException

        for row in response.json()["data"]:
            release_date, docket, _, _, link, status, file_path = row
            title = fromstring(link).text_content()
            self.cases.append(
                {
                    "date": release_date,
                    "docket": docket,
                    "url": f"{self.base_url}/{file_path}",
                    "name": titlecase(title.rsplit(" [", 1)[0]),
                    "status": self._get_status(status.lower()),
                }
            )

    def _get_status(self, title: str) -> str:
        """Get precedential status from title string.

        return: The precedential status of the case.
        """
        if "nonprecedential" in title:
            status = "Unpublished"
        elif "precedential" in title:
            status = "Published"
        else:
            status = "Unknown"
        return status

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
              | Petitions?\s+for\s+review\s+of\s+the\s+
              | On\s+Petition\s+for\s+Writ\s+of\s+Mandamus\s+to\s+the\s+
            )
            (?P<lower_court>[^.]+?)
            (?=\s*(?:\.|(?:in\s+)?Nos?\.))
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
