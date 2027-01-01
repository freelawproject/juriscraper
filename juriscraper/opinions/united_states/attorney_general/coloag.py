"""Scraper for the Colorado Attorney General
CourtID: coloag
Court Short Name: Colorado Attorney General
History:
    2026-11-29: Rebuilt for the current Vue-based opinion index
"""

import json
import re
from datetime import date

from dateutil import parser as date_parser
from lxml.html import HtmlElement
from typing_extensions import override

from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = "https://coag.gov/attorney-general-opinions/"
        # The site's WAF challenges the default user agent.
        self.request["headers"]["User-Agent"] = self.chrome_user_agent
        self.needs_special_headers = True
        self.expected_content_types = ["application/pdf"]
        self.should_have_results = True
        self.back_scrape_iterable = list(range(1994, date.today().year + 1))

    @staticmethod
    def _get_cards(html: HtmlElement) -> list[dict]:
        """Get the year cards hidden in the Vue ``:layouts`` attribute."""
        for element in html.iter():
            for key, value in element.attrib.items():
                if key.endswith(":layouts"):
                    data = json.loads(value)
                    return data.get("2", {}).get("cards", [])
        return []

    @override
    async def _download(self, request_dict: dict | None = None):
        if self.test_mode_enabled():
            return await super()._download(request_dict)

        index_html = await super()._download(request_dict)
        cards = self._get_cards(index_html)
        if not cards:
            return index_html
        # The newest year is the first card on the index page.
        self.url = cards[0]["link"]["url"]
        return await super()._download(request_dict)

    @override
    def _process_html(self) -> None:
        if self.html is None:
            return
        for paragraph in self.html.xpath("//main//p"):
            text = " ".join(paragraph.text_content().split())
            match = re.search(r"No[.\-]?\s*(\d{2})\s*[-–]\s*(\d+)", text, re.I)
            links = paragraph.xpath(".//a[contains(@href, '.pdf')]/@href")
            if not match or not links:
                continue

            short_year = int(match.group(1))
            year = 2000 + short_year if short_year < 50 else 1900 + short_year
            docket = f"{short_year:02d}-{int(match.group(2)):02d}"
            summary = re.sub(
                r"^No[.\-]?\s*\d{2}\s*[-–]\s*\d+\s*(\(PDF\))?\s*[–-]?\s*",
                "",
                text,
                flags=re.I,
            ).strip(" ()\t")

            self.cases.append(
                {
                    "name": f"Colorado Attorney General Opinion No. {docket}",
                    "docket": docket,
                    "date": f"{year}-07-01",
                    "date_filed_is_approximate": True,
                    "url": links[0],
                    "summary": summary,
                    "status": "Published",
                }
            )

    async def _download_backwards(self, year: int) -> None:
        # super()._download() always reads self.url, so keep the index URL intact
        # across calls — otherwise the next year would re-fetch a year page.
        index_url = self.url
        index_html = await super()._download()
        for card in self._get_cards(index_html):
            if str(year) in card.get("heading", ""):
                self.url = card["link"]["url"]
                self.html = await super()._download()
                self.url = index_url
                return
        self.html = None
        self.url = index_url

    @override
    def extract_from_text(self, scraped_text: str) -> dict:
        text = re.sub(r"\s+", " ", scraped_text[:1500])
        metadata: dict = {}

        date_match = re.search(
            r"([A-Z][a-z]+ \d{1,2}, ?\d{4})|(\d{1,2}/\d{1,2}/\d{4})", text
        )
        if date_match:
            parsed = date_parser.parse(date_match.group())
            metadata["OpinionCluster"] = {
                "date_filed": parsed.strftime("%Y-%m-%d"),
                "date_filed_is_approximate": False,
            }

        judge_match = re.search(
            r"([A-Z][A-Z.\-]*(?:\s+[A-Z][A-Z.\-]*){1,4})\s*\)?\s*,?\s+Attorney General",
            text,
        )
        if judge_match:
            metadata.setdefault("OpinionCluster", {})["judges"] = titlecase(
                judge_match.group(1)
            )

        return metadata
