"""Scraper for the Louisiana Attorney General
CourtID: laag
Court Short Name: Louisiana Attorney General
"""

import re
from datetime import date, timedelta
from urllib.parse import urljoin

from typing_extensions import override

from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # CourtListener's Columbia import covers opinions through November 2011.
    # The source goes back to 1990.
    first_opinion_date = date(2011, 12, 1)
    # The search is not paginated: it returns every opinion released in the
    # range. A range that includes 2003-12-04 gets an HTTP 405, whatever its
    # width.
    days_interval = 365
    _no_summary_re = re.compile(
        r"(?i)(?:Opinion [\w-]+: )?"
        r"(?:No Summary is available|Summary Information Not Available)\.?"
    )
    _closing_re = re.compile(
        r"(?i)(?:yours very truly|very truly yours|sincerely(?: yours)?"
        r"|(?:with )?best regards)[ ,.]*"
    )
    # Attorneys General since `first_opinion_date`, as printed in their
    # signature blocks, keyed by the letters of the name.
    _attorneys_general = {
        "JAMESDBUDDYCALDWELL": 'JAMES D. "BUDDY" CALDWELL',
        "JEFFLANDRY": "JEFF LANDRY",
        "LIZMURRILL": "LIZ MURRILL",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = "https://ag.louisiana.gov/Opinion/Search"
        self.method = "POST"
        self.status = "Published"
        today = date.today()
        self._set_parameters(today - timedelta(days=30), today)
        self.make_backscrape_iterable(kwargs)

    def _set_parameters(self, start: date, end: date) -> None:
        """Set the form data of the search

        :param start: first release date to include
        :param end: last release date to include
        """
        self.parameters = {
            "SearchTerm": "",
            "StartDate": start.strftime("%m/%d/%Y"),
            "EndDate": end.strftime("%m/%d/%Y"),
        }

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        self._set_parameters(*dates)
        self.html = await self._download()
        self._process_html()

    @override
    def _process_html(self) -> None:
        if self.html is None:
            return

        for card in self.html.xpath(
            "//div[contains(@class, 'opinion-summary')]"
        ):
            title = card.xpath("string(.//h5[contains(@class, 'card-title')])")
            # The number's year is often not the release year, and a suffix
            # (26-0006A) marks a separate opinion.
            docket = title.strip().removeprefix("Opinion:").strip()
            footer = card.xpath(".//div[contains(@class, 'card-footer')]")[0]
            released = footer.xpath("string(b)").strip()
            summary = " ".join(
                card.xpath(
                    "string(.//p[contains(@class, 'card-text')])"
                ).split()
            )
            if self._no_summary_re.fullmatch(summary):
                summary = ""

            self.cases.append(
                {
                    "docket": docket,
                    "name": f"Louisiana Attorney General Opinion No. {docket}",
                    "date": released.removeprefix("Released:").strip(),
                    "url": urljoin(self.url, footer.xpath(".//a/@href")[0]),
                    "summary": summary,
                }
            )

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract the Attorney General's name from the signature block

        The opinions are scanned images, so the text usually comes from OCR,
        and the handwritten signature often garbles the name printed under
        the closing. A name that can't be read is left out.

        :param scraped_text: the text of the opinion
        :return: the Attorney General as `OpinionCluster.judges`, if found
        """
        lines = [
            line.strip() for line in scraped_text.splitlines() if line.strip()
        ]
        for index, line in enumerate(lines[:-1]):
            if not self._closing_re.fullmatch(line):
                continue
            letters = re.sub(r"[^A-Z]", "", lines[index + 1].upper())
            if name := self._attorneys_general.get(letters):
                return {
                    "OpinionCluster": {"judges": f"{name}, Attorney General"}
                }
            # A later closing would be that of an attached letter.
            break
        return {}
