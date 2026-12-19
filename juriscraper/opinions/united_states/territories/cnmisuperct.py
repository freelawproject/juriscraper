"""Scraper for the Superior Court of the Commonwealth of the Northern Mariana Islands
CourtID: cnmisuperct
Court Short Name: NMI Superior Court
"""

from datetime import date
from urllib.parse import urljoin

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    use_urllib = True  # The site challenges the default HTTP client
    base_url = "https://cnmilaw.gov/documents?type=case&court=Superior"
    first_opinion_date = date(1989, 1, 1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = f"{self.base_url}&year={date.today().year}"
        self.status = "Unpublished"
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        if self.html is None:
            return
        for row in self.html.xpath(".//a[@class='pdf-link']/ancestor::tr"):
            cells = row.xpath("./td")
            links = row.xpath(".//a[@class='pdf-link']/@href")
            if len(cells) < 6 or not links:
                logger.warning(
                    "cnmisuperct: skipping row with %d cells and %d pdf links",
                    len(cells),
                    len(links),
                )
                continue

            self.cases.append(
                {
                    "name": cells[0].text_content().strip(),
                    "docket": cells[1].text_content().strip(),
                    "summary": cells[2].text_content().strip(),
                    "date": cells[3].text_content().strip(),
                    "judge": titlecase(
                        cells[4].text_content().strip().lower()
                    ),
                    "url": urljoin(self.url, links[0]),
                }
            )

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        start = kwargs.get("backscrape_start")
        end = kwargs.get("backscrape_end")
        start = int(start) if start else self.first_opinion_date.year
        end = int(end) if end else date.today().year
        self.back_scrape_iterable = list(range(start, end + 1))

    @override
    async def _download_backwards(self, year: int) -> None:
        self.url = f"{self.base_url}&year={year}"
        self.html = await self._download()
        self._process_html()
