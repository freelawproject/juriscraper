"""Scraper for the United States Court of Federal Claims
CourtID: uscfc
Court Short Name: Fed. Cl.

Notes:
    Scraper adapted for new website as of February 20, 2014.
    2024-10-23, grossir: implemented new site

    The court's site only lists the last year of opinions, and its "Legacy
    Opinions" search stops at 2013. For everything in between the court links
    to govinfo.gov, which is what the backscraper uses
"""

import json
import re
from datetime import date, timedelta
from urllib.parse import urljoin

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    judge_regex = re.compile(r"Signed by[\w\s]+(Master|Judge)(?P<judge>.+?)\(")
    other_date_regex = re.compile(r"\([Oo]riginally filed:?[\d\s/]+\)")

    # govinfo's first opinions for this court are from January 2014
    first_opinion_date = date(2014, 1, 1)
    days_interval = 7
    backscrape_url = "https://www.govinfo.gov/wssearch/search"
    backscrape_page_size = 100
    court_name = "United States Court of Federal Claims"
    # "{collection}. {court}. {docket text}. Monday, December 4, 2017."
    govinfo_regex = re.compile(
        r"Court of Federal Claims\. (?P<text>.*?)\.? "
        r"\w+day, (?P<date>\w+ \d{1,2}, \d{4})\.?$",
        re.DOTALL,
    )
    govinfo_docket_regex = re.compile(r"(?P<yy>\d{2})-0*(?P<number>\d+)")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.url = "https://ecf.cofc.uscourts.gov/cgi-bin/CFC_RecentOpinionsOfTheCourt.pl"
        self.court_id = self.__module__
        self.is_vaccine = "uscfc_vaccine" in self.court_id
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        """The site returns a page with all opinions for this time period
        The opinions are inside a <script> tag, as a Javascript constant
        that will be parsed using json.loads
        """
        judges_mapper = {
            option.get("value"): option.text_content()
            for option in self.html.xpath("//select[@name='judge']//option")
        }
        judges_mapper.pop("UNKNOWN", "")
        judges_mapper.pop("all", "")

        raw_data = (
            self.html.xpath("//script")[0]
            .text_content()
            .strip()
            .strip("; ")
            .split("= ", 1)[1]
        )

        self.process_opinions(json.loads(raw_data), judges_mapper)

    def process_opinions(
        self, opinions: list[dict], judges_mapper: dict[str, str]
    ) -> None:
        """Parse the opinions into cases

        :param opinions: dicts with the keys used by the court's site
        :param judges_mapper: maps the "judge" key to the judge's name
        :return: None
        """
        for opinion in opinions:
            docket, name = opinion["title"].split(" &bull; ", 1)

            summary = opinion["text"]
            if judge_match := self.judge_regex.search(summary):
                judge = judge_match.group("judge").strip(" .()")
                # Remove: "Signed by ... . Service on parties made"
                summary = summary[: judge_match.start()].strip(", .()")
            else:
                judge = judges_mapper.get(opinion["judge"], "")

            other_date = ""
            if other_date_match := self.other_date_regex.search(summary):
                other_date = other_date_match.group(0).strip("() ")
                summary = re.sub(self.other_date_regex, "", summary)

            if opinion["criteria"] == "unreported":
                status = "Unpublished"
            elif opinion["criteria"] == "reported":
                status = "Published"
            else:
                status = "Unknown"

            parsed_case = {
                # Some opinions have relative links,
                # e.g. "/cofc/opinions/25-11281-parks-....pdf"
                "url": urljoin(self.url, opinion["link"]),
                "date": opinion["date"],
                "other_date": other_date,
                "status": status,
                "summary": summary,
                "judge": judge,
                "name": titlecase(name),
                "docket": docket,
            }

            # Append a "V" as seen in the opinions PDF for the vaccine
            # claims. This will help disambiguation, in case docket
            # numbers collide
            if self.is_vaccine and not docket.lower().endswith("v"):
                yy, number = docket.split("-")
                parsed_case["docket"] = f"{yy}-{number.zfill(4)}V"

            self.cases.append(parsed_case)

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Get the opinions published in a date range from govinfo's search

        The search returns up to 100 results per page, and its pages may
        overlap; so, ranges with more results are split when possible

        :param dates: (start, end) dates
        :return: None
        """
        logger.info("Backscraping for range %s %s", *dates)
        self.url = self.backscrape_url
        self.method = "POST"
        self.parameters = {}

        rows = {}
        ranges = [dates]
        while ranges:
            start, end = ranges.pop()
            page = 0
            while True:
                self.request["parameters"]["json"] = {
                    "historical": True,
                    "offset": page,
                    "query": f"collection:(USCOURTS) AND publishdate:range({start:%Y-%m-%d},{end:%Y-%m-%d}) AND courtname:({self.court_name})",
                    "pageSize": self.backscrape_page_size,
                    "sortBy": "2",  # 2 -> newest to oldest
                }
                response = await self._download()
                results = response.get("resultSet") or []
                total = response.get("iTotalCount", 0)

                if total > self.backscrape_page_size and start < end:
                    middle = start + (end - start) // 2
                    ranges.append((start, middle))
                    ranges.append((middle + timedelta(days=1), end))
                    break

                rows.update({row["fieldMap"]["url"]: row for row in results})
                page += 1
                if not results or page * self.backscrape_page_size >= total:
                    break

        opinions = [self.parse_govinfo_row(row) for row in rows.values()]
        self.process_opinions([o for o in opinions if o], {})

    def parse_govinfo_row(self, row: dict) -> dict | None:
        """Convert a govinfo search result to the format of the court's site

        Opinions signed by a special master belong to `uscfc_vaccine`;
        everything else, including a judge's review of a vaccine decision,
        belongs to `uscfc`. This mirrors the split of the court's site

        :param row: a search result
        :return: the opinion, or None if it should be skipped
        """
        field_map = row["fieldMap"]
        match = self.govinfo_regex.search(row["line2"])
        if not match:
            logger.warning("Skipping row %s", row["line2"])
            return None

        text = match.group("text")
        if judge_match := self.judge_regex.search(text):
            is_special_master = judge_match.group(1) == "Master"
        else:
            # no signature, or a truncated text
            is_special_master = (
                "-vv-" in field_map["granuleid"]
                and "JUDGE VACCINE" not in text.upper()
            )
        if is_special_master != self.is_vaccine:
            return None

        docket = row["line1"].split(" - ")[0]
        if docket_match := self.govinfo_docket_regex.fullmatch(docket):
            # govinfo pads the number: "14-021"; the court's site does
            # not: "14-21"
            docket = f"{docket_match['yy']}-{docket_match['number']}"

        if "UNREPORTED" in text or self.is_vaccine:
            # the court's site marks all special masters' decisions as
            # unreported
            criteria = "unreported"
        elif "REPORTED" in text:
            criteria = "reported"
        else:
            criteria = "unknown"

        return {
            "title": f"{docket} &bull; {field_map['title']}",
            "text": text,
            "date": match.group("date"),
            "link": field_map["url"],
            "criteria": criteria,
            "judge": "",
        }
