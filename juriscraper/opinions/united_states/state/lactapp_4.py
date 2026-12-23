"""Scraper for Louisiana Court of Appeal, Fourth Circuit
CourtID: lactapp_4
Court Short Name: La. Ct. App. 4th Cir.
Author: Luis-manzur
History:
  2025-04-22: Created by Luis-manzur
  2026-11-29: Updated to the redesigned site, which broke the scraper
"""

import re
from calendar import monthrange
from datetime import date, datetime

from lxml.html import HtmlElement
from typing_extensions import override

from juriscraper.lib.date_utils import unique_year_month
from juriscraper.lib.string_utils import titlecase
from juriscraper.lib.type_utils import OpinionType
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The search forms offer years since 1992, but as of November 2026
    # they return no opinions previous to 2016-02-17
    first_opinion_date = datetime(2016, 2, 1)
    days_interval = 1
    date_search_target = "ctl00$Main$btnOpDateSearch"
    null_date = "12/30/1899"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        # the opinion search forms moved here from Default.aspx
        self.url = "https://www.la4th.org/Search.aspx"
        self.search_date = datetime.today()
        self.make_backscrape_iterable(kwargs)
        self.status = "Published"
        self.parameters = {
            "__EVENTTARGET": "ctl00$Main$btnOpMonthYearSearch",
        }

    @override
    def _process_html(self) -> None:
        """Process the HTML to extract case details.

        :return None
        """

        # XPath for the opinion results
        opinion_results_xpath = "//div[contains(@class, 'opinion-result')]"
        results = self.html.xpath(opinion_results_xpath)

        self.cases = []
        for result in results:
            docket = result.xpath(".//strong/text()")[0]
            # The parties are split by a "vs." span:
            # <strong>Parties:</strong> A <span>vs.</span><span> versus </span> B
            parties = result.xpath(
                ".//p[strong[contains(text(), 'Parties')]]/text()"
            )
            if parties:
                name = " VS. ".join(p.strip() for p in parties if p.strip())
            else:
                # layout previous to the 2026 redesign
                name = result.xpath(".//p[not(strong)]/text()")[0]
            name = name.replace(" VS. .", ".").strip()
            # Some results have no decree
            decree = "".join(
                result.xpath(".//p[strong[contains(text(), 'Decree')]]/text()")
            ).strip()
            # "Opinion Date:", or "Decision Date:" for writ dispositions
            date = result.xpath(
                ".//p[strong[contains(text(), ' Date')]]/text()"
            )[0].strip()
            download_url = result.xpath(".//p/a/@href")[0]

            self.cases.append(
                {
                    "docket": docket.strip(),
                    "name": titlecase(name),
                    "disposition": titlecase(decree),
                    "date": date,
                    "url": download_url,
                }
            )

    def update_parameters(self) -> None:
        """Set year and month values in the parameters for the search.

        Updates the parameters for the search request with the current search date.

        :return None
        """
        self.parameters.update(
            {
                "ctl00$Main$ddlOpMonth": self.search_date.strftime("%B"),
                "ctl00$Main$ddlOpYear": self.search_date.strftime("%Y"),
            }
        )

        for input in self.html.xpath('//input[@type="hidden"][@name]'):
            name = input.get("name")
            value = input.get("value", "")

            self.parameters[name] = value

    async def _download_backwards(self, search_date: date) -> None:
        """Download and process HTML for a given target date.

        :param search_date (date): The date for which to download and process opinions.
        :return: None; sets the target date, downloads the corresponding HTML
        and processes the HTML to extract case details.
        """
        self.search_date = search_date
        self.html = await self._download()
        self._process_html()
        if self.cases:
            return

        # Opinions previous to July 2017 have no "Opinion Date" on the
        # source, where it is shown as "12/30/1899", so the search by month
        # can't find them. They can only be found by the search by date
        cases = []
        month_target = self.parameters["__EVENTTARGET"]
        self.parameters["__EVENTTARGET"] = self.date_search_target
        for day in range(
            1, monthrange(search_date.year, search_date.month)[1] + 1
        ):
            day_date = search_date.replace(day=day)
            if day_date.weekday() > 4:
                continue
            searched = day_date.strftime("%m/%d/%Y")
            self.parameters["ctl00$Main$txtOpDate"] = searched
            self.html = await self._download()
            self._process_html()
            for case in self.cases:
                if case["date"] == self.null_date:
                    case["date"] = searched
            cases.extend(self.cases)

        self.parameters["__EVENTTARGET"] = month_target
        self.cases = cases

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Make back scrape iterable

        :param kwargs: the back scraping params
        :return: None
        """
        super().make_backscrape_iterable(kwargs)
        self.back_scrape_iterable = unique_year_month(
            self.back_scrape_iterable
        )

    async def _download(self, request_dict=None) -> HtmlElement:
        """Download the HTML content for the current search state.

        :param request_dict (dict, optional): Additional request parameters.
        :return lxml.html.HtmlElement: The downloaded HTML content.
        """
        if not self.test_mode_enabled():
            if not self.html:
                self.html = await super()._download()

            self.update_parameters()
            self.method = "POST"
        return await super()._download()

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extracts structured metadata from the provided opinion text.

        :param scraped_text: The content of the document downloaded
        :return Metadata to be added to the case
        """
        metadata: ExtractedMetaData = {
            "OpinionCluster": {},
            "Opinion": {},
            "Docket": {},
        }
        pattern = r"^\s+[*]{6,}\n(?P<judge>.*)\s+[*]{6,}$"
        pattern2 = r"\s+\*{5,}(?:.*\n)*?\s+(\s+(?P<judge>.*)[,.] J\..*(RESULT|REASON|CONCUR))"
        pattern3 = r"\(Court composed of (?P<judges>.*?)\)"

        m = re.search(pattern, scraped_text, flags=re.MULTILINE)
        m2 = re.search(pattern2, scraped_text, flags=re.MULTILINE)
        m3 = re.search(pattern3, scraped_text, flags=re.DOTALL)

        if m:
            metadata["Opinion"]["author_str"] = titlecase(
                m.groups()[0].strip().replace("\n", "").capitalize()
            )
            metadata["Opinion"]["type"] = OpinionType.MAJORITY.value

        elif m2:
            metadata["Opinion"]["author_str"] = titlecase(
                m2.group("judge").split(" ")[-1].strip()
            )

            match = re.search(r"\*{7,}\s*(.*)", scraped_text, flags=re.DOTALL)

            text = match.group(1).lower() if match else ""
            if "in part" in text:
                metadata["Opinion"]["type"] = (
                    OpinionType.CONCURRING_IN_PART_AND_DISSENTING_IN_PART.value
                )
            elif "concurs" in text or "concurring" in text:
                metadata["Opinion"]["type"] = OpinionType.CONCURRENCE.value
            elif "dissents" in text or "dissenting" in text:
                metadata["Opinion"]["type"] = OpinionType.DISSENT.value

        if m3:
            judges = (
                m3.groups()[0]
                .strip()
                .replace("\n", " ")
                .replace(", ", "; ")
                .replace(",", "; ")
            )

            metadata["OpinionCluster"]["judges"] = judges
            metadata["Docket"]["panel_str"] = judges

        return metadata
