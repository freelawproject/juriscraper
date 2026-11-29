import re
from datetime import date, datetime, timedelta

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    lower_court_regex = re.compile(r"FROM THE (?P<lower_court>.+)")
    # oldest opinion of the list
    first_opinion_date = date(1995, 6, 9)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = "http://www.courts.state.va.us/scndex.htm"
        self.status = "Published"
        self.should_have_results = True
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        """Parses the HTML content to extract case information.

        :return: None
        """
        if self.test_mode_enabled():
            today = datetime.strptime("11/20/2023", "%m/%d/%Y").date()
        else:
            today = date.today()

        html = self.html
        if html is None:
            return

        for row in html.xpath("//p"):
            case = self._parse_row(row)
            if not case:
                continue

            # Revised opinions are collected again on their revision date
            date_str = case.pop("revised") or case["date"]
            date_object = datetime.strptime(date_str, "%m/%d/%Y").date()
            if date_object < today - timedelta(days=60):
                # Stop after two months
                break

            case["date"] = date_str
            self.cases.append(case)

    def _parse_row(self, row) -> dict | None:
        """Parse a row of the opinions list

        :param row: a `p` element
        :return: the case dict, with an extra `revised` key that holds the
            revision date, if any; None if the row is not an opinion
        """
        # Consolidated cases have extra links to the anchors of their
        # companion cases. Withdrawn opinions have no link to a document
        links = row.xpath(".//a[contains(@href, 'opinions/')]")
        names = row.xpath(".//b/text()")
        if not links or not names:
            return None
        name = names[0].strip()

        # Companion cases have their record number in the anchor, and a
        # "Combined case with Record No. ..." link to the lead case document
        docket = row.xpath("string(.//a[@name])").strip() or links[0].text

        text = row.text_content().split(name, 1)[1].strip()
        date_str, _, summary = text.partition("\n")

        # "12/17/2015   (Revised 03/13/2017)"
        date_filed, _, revised = date_str.partition("Revised")

        return {
            "name": name,
            "docket": docket.strip(" '\""),
            "url": links[0].get("href"),
            "summary": " ".join(summary.split()),
            "date": date_filed.strip(" ("),
            "revised": revised.strip(" )"),
        }

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Build a single (start, end) date tuple

        The source is a single page that lists every opinion, so a single
        element is used to download it only once

        :param kwargs: may contain `backscrape_start` and `backscrape_end`
            in "%Y/%m/%d" format. Defaults to all the available opinions
        :return: None; sets self.back_scrape_iterable in place
        """
        start = kwargs.get("backscrape_start")
        end = kwargs.get("backscrape_end")

        start = (
            datetime.strptime(start, "%Y/%m/%d").date()
            if start
            else self.first_opinion_date
        )
        end = (
            datetime.strptime(end, "%Y/%m/%d").date() if end else date.today()
        )
        self.back_scrape_iterable = [(start, end)]

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Collect the opinions of the list which were filed in the range

        Revised opinions are collected by their original filing date

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)

        html = await self._download()
        if html is None:
            return

        for row in html.xpath("//p"):
            case = self._parse_row(row)
            if not case:
                continue

            del case["revised"]
            filed = datetime.strptime(case["date"], "%m/%d/%Y").date()
            if start <= filed <= end:
                self.cases.append(case)

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract lower court from the scraped text.

        :param scraped_text: The text to extract from.
        :return: A dictionary with the metadata.
        """
        if match := self.lower_court_regex.search(scraped_text[:1000]):
            lower_court = re.sub(
                r"\s+", " ", match.group("lower_court")
            ).strip()
            return {
                "Docket": {
                    "appeal_from_str": titlecase(lower_court),
                }
            }

        return {}
