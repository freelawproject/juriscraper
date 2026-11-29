import re
from datetime import date
from urllib.parse import urlencode

from lxml import html
from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import convert_date_string
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The search has a stray 2001 opinion; continuous coverage starts here
    first_opinion_date = date(2007, 9, 5)
    days_interval = 30
    search_url = "https://www.ca10.uscourts.gov/opinion/search"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.url = (
            "http://www.ca10.uscourts.gov/opinions/new/daily_decisions.rss"
        )
        self.court_id = self.__module__
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        for item in self.html.xpath(".//item"):
            for e in item.xpath(
                ".//description/text()",
                namespaces={"dc": "http://purl.org/dc/elements/1.1/"},
            ):
                if "Published Opinion" in e:
                    status = "Published"
                else:
                    status = "Unpublished"
                docket = e.split()[1].strip()
            date = convert_date_string(item.xpath(".//pubdate/text()")[0])
            formatted_date = date.strftime("%Y-%m-%d")

            lower_court = (
                item.xpath(
                    ".//*[local-name()='dc:creator' or local-name()='creator']/text()"
                )[0]
                .split("-")[0]
                .strip()
            )

            self.cases.append(
                {
                    "url": html.tostring(item.xpath("link")[0], method="text")
                    .decode()
                    .replace("\\n", "")
                    .strip(),
                    "name": item.xpath(".//title/text()")[0],
                    "date": formatted_date,
                    "status": status,
                    "docket": docket,
                    "lower_court": lower_court,
                }
            )

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Page through the court's decision search for a date range

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)

        page = 0
        while True:
            params = {
                "field_opinion_date_value[min][date]": start.strftime(
                    "%m/%d/%Y"
                ),
                "field_opinion_date_value[max][date]": end.strftime(
                    "%m/%d/%Y"
                ),
                "page": page,
            }
            self.url = f"{self.search_url}?{urlencode(params)}"
            self.html = await self._download()
            if not self._process_search_html():
                break
            page += 1

    def _process_search_html(self) -> bool:
        """Parse a page of the decision search results

        The results table does not show the precedential status, so it is
        set to "Unknown" and picked up from the document's text in
        `extract_from_text`

        :return: True if there is a next page of results
        """
        search_html = self.html
        if search_html is None:
            return False

        for row in search_html.xpath(
            "//table[contains(@class, 'views-table')]/tbody/tr"
        ):
            self.cases.append(
                {
                    "url": row.xpath("td[5]/a/@href")[0],
                    "name": row.xpath("string(td[2])").strip(),
                    "date": row.xpath("string(td[3])").strip(),
                    "status": "Unknown",
                    # consolidated dockets are whitespace separated
                    "docket": ", ".join(row.xpath("string(td[1])").split()),
                    "lower_court": row.xpath("string(td[4])")
                    .split(" - ")[0]
                    .strip(),
                }
            )

        return bool(
            search_html.xpath("//li[contains(@class, 'pager__item--next')]")
        )

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract the precedential status from the document's heading

        Published opinions have a "PUBLISH" mark on the heading. Unpublished
        dispositions are titled "ORDER AND JUDGMENT" or "ORDER DENYING
        CERTIFICATE OF APPEALABILITY", and usually have a footnote stating
        that they are "not binding precedent"

        :param scraped_text: The text to extract from.
        :return: A dictionary with the metadata.
        """
        if re.search(r"\bPUBLISH\b", scraped_text[:2000]):
            status = "Published"
        elif re.search(
            r"ORDER\s+AND\s+JUDGMENT|ORDER\s+DENYING|not\s+binding\s+precedent",
            scraped_text[:5000],
        ):
            status = "Unpublished"
        else:
            return {}

        return {"OpinionCluster": {"precedential_status": status}}
