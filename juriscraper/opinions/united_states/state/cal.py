import re
from datetime import date, datetime

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    court_code = "S"
    division = ""
    date_regex = re.compile(r"\s*\d\d?/\d\d?/\d\d| filed")
    # Unpublished titles end with the district and division, e.g. "CA4/1"
    court_suffix_regex = re.compile(r"\s+CA\d(/\d)?$")
    # Filing date in the title, e.g. "P. v. Vonner 8/16/04 CA2/6"
    filed_regex = re.compile(r"\d\d?/\d\d?/\d\d(?!\d)")
    # The only listing that goes back further than 120 days is "Review
    # Granted Opinions" (Courts=R). It is a single page with the Court of
    # Appeal opinions of every district in which the Supreme Court granted
    # review. Opinions where review was not granted can't be backscraped
    backscrape_court_code = "R"
    # filing date of the oldest opinion in that listing
    first_opinion_date = date(2001, 5, 31)

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("verify", False)
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        # Unpublished opinions have their own page, scraped by the `_u` modules
        if self.court_id.endswith("_u"):
            self.status = "Unpublished"
            page = "npopinions"
        else:
            self.status = "Published"
            page = "opinions"
        self.url = f"https://www.courts.ca.gov/cms/{page}.htm?Courts={self.court_code}"
        # www.courts.ca.gov redirects to this host
        self.backscrape_url = f"https://www4.courts.ca.gov/cms/{page}.htm?Courts={self.backscrape_court_code}"
        self.should_have_results = True
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        for row in self.html.xpath("//table/tr[not(th)]"):
            name = row.xpath(".//*[@class='op-title']/text()")[0]

            split = self.court_suffix_regex.sub(
                "", self.date_regex.split(name)[0]
            )
            if "P. v. " in split:
                case_name = split.replace("P. ", "People ")
            else:
                case_name = split

            url = row.xpath(".//a[@class='op-link']/@href")[0]
            date_filed = row.xpath(".//*[@class='op-date']/text()")[0]
            docket = row.xpath(".//*[@class='op-case']/text()")[0]
            case = {
                "name": case_name,
                "url": url,
                "date": date_filed,
                "docket": docket,
            }
            if self.division:
                case["division"] = self.division

            self.cases.append(case)

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Build a single (start, end) date tuple

        The source is a single page that can't be queried by date, so a
        single element is used to download it only once

        :param kwargs: may contain `backscrape_start` and `backscrape_end`
            in "%Y/%m/%d" format. Defaults to the whole listing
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
        """Collect this court's opinions filed in the range from the
        "Review Granted Opinions" listing

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)
        self.url = self.backscrape_url
        html = await self._download()
        if html is None:
            return
        self.html = html
        self._process_html()

        cases = []
        rows = html.xpath("//table/tr[not(th)]")
        for case, row in zip(self.cases, rows):
            # the listing has every district; docket numbers start with
            # the court's letter
            if not case["docket"].startswith(self.court_code):
                continue

            # The listing's date is the date review was granted; the
            # filing date is in the title
            title = row.xpath(".//*[@class='op-title']/text()")[0]
            filed = None
            if match := self.filed_regex.search(title):
                try:
                    filed = datetime.strptime(match.group(0), "%m/%d/%y")
                    case["date"] = filed.strftime("%m/%d/%Y")
                except ValueError:
                    pass
            if filed is None:
                logger.warning("No filing date in title '%s'", title.strip())
                filed = datetime.strptime(case["date"], "%b %d, %Y")
                case["date_filed_is_approximate"] = True

            if start <= filed.date() <= end:
                # some apostrophes are broken in the source
                case["name"] = case["name"].replace("\ufffd", "'").strip()
                cases.append(case)

        self.cases = cases

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract lower court and case number from the scraped text.

        :param scraped_text: The text to extract from.
        :return: A dictionary with the metadata.
        """
        pattern = re.compile(
            r"S\d+\s*\n"
            r"(?P<lower_court>.+?)\s*$"
            r"(\s*\n\s*)"
            r"(?P<lower_court_number>[A-Z0-9]{4,})\s*$",
            re.MULTILINE,
        )

        lower_court = ""
        lower_court_number = ""

        if match := pattern.search(scraped_text):
            lower_court = re.sub(
                r"\s+", " ", match.group("lower_court")
            ).strip()
            lower_court_number = match.group("lower_court_number").strip()

        result: ExtractedMetaData = {}
        if lower_court or lower_court_number:
            if lower_court:
                result["Docket"] = {}
                result["Docket"]["appeal_from_str"] = lower_court
            if lower_court_number:
                result["OriginatingCourtInformation"] = {}
                result["OriginatingCourtInformation"]["docket_number"] = (
                    lower_court_number
                )

        return result
