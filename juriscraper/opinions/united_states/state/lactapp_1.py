"""Scraper for Louisiana Court of Appeal, First Circuit
CourtID: lactapp_1
Court Short Name: La. Ct. App. 1st Cir.
Author: mmantel
History:
  2019-11-24: Created by mmantel
  2025-07-21: Updated by quevon24
  2026-11-29: Added backscraper over the yearly archive pages
"""

import json
import re
from datetime import date, datetime

import httpx
from typing_extensions import override

from juriscraper.AbstractSite import UnexpectedRequestResponseException, logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The "Decisions" page links to a page for each year. Up to 2005 the
    # years are grouped in a single page, which is not supported
    decisions_url = "https://lafcca.hosted2.civiclive.com/decisions"
    first_opinion_date = date(2006, 1, 1)
    # ContentItemListUI('214426', null, '[]', {"ContextId":214425,...
    list_params_regex = re.compile(
        r"ContentItemListUI\('(?P<parent_id>\d+)'[^{]+(?={)"
    )
    list_params_keys = (
        "ContextId",
        "OneLink",
        "RawUrl",
        "Extension",
        "PortalId",
        "PageId",
        "InstanceId",
    )

    # The archive pages group the documents by the year of the docket
    # number, and name them like "2017 CA 0050 Decision Appeal", with no
    # case name. Their creation date is the date of a bulk upload. The
    # case name and the decision date are only available in the document
    placeholder_name = "Placeholder case name"
    archive_name_regex = re.compile(
        r"^(\d{4} [A-Z]{2} \d+R? )?(R\s+)?(Deci\w+\s+[A-Z]|Notice\s+Judgment)"
        r"|\bRecord\s+Vol"
    )
    archive_opinion_regex = re.compile(r"Decision\s+Appeal")
    # The decision date is stamped next to "Judgment Rendered:", or on the
    # line below or above it, and the OCR reads it like "NOV O 1 2017",
    # "_S_E_P_l_5_2_01_7_" or "1JAN 2 3 2018". The stamp has 2 day digits, so
    # a single digit means that the OCR lost the other one
    judgment_regex = re.compile(
        r"^(?P<above>.*)\s*\n.*?(?:Rendered|Date\s+\w+\s*Judgment)"
        r"(?P<stamp>.*)\s*(?P<below>.*)",
        re.I | re.M,
    )
    stamp_regex = re.compile(
        r"(?P<month>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*?"
        r"(?P<day>[\dOoIl]{2})(?P<year>20[\dOoIl]{2})(?![\dOoIl])",
        re.I,
    )
    docket_regex = re.compile(
        r"\b20\d{2}\s?[A-Z]{2}\s?\d{4}(?:\s?R\d?)?\b", re.I
    )
    # Consolidated cases have a caption for each docket number
    consolidated_regex = re.compile(
        r"(?:\bAND\b|\bNO\.|\bNUMBER\b|[\s-])*"
        rf"(?:\bCONSOLIDATED\s+WITH\b|\bC/ ?W\b|{docket_regex.pattern})",
        re.I,
    )
    # Text in a line of the layout, up to a gap of 3 spaces
    segment_regex = re.compile(r"\S+(?: {1,2}\S+)*")
    # Captions with characters out of this set have OCR noise
    clean_name_regex = re.compile(r"[A-Z0-9][A-Z0-9 .,'&()/#:;-]{4,399}", re.I)
    # A caption without these words lost a line, or is OCR noise
    name_structure_regex = re.compile(
        r"\S V(?:ERSU)?S\.? \S|^IN RE\b"
        r"|\b(?:SUCCESSIONS?|INTEREST|MATTER|INTERDICTION) OF ",
        re.I,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.status = "Unknown"
        self.base_url = "https://lafcca.hosted2.civiclive.com/portal/svc/ContentItemSvc.asmx/GetItemList"
        self.url = self.base_url
        self.method = "POST"
        self.should_have_results = True

        if datetime.now().year != 2026:
            logger.error("Update lactapp_1 parameters from 2026 parameters")

        # This payload is specific for 2026
        self.payload = {
            "parentId": "310729",
            "Params": json.dumps(
                {
                    "ContextId": 310728,
                    "OneLink": "/cms/One.aspx",
                    "RawUrl": "/decisions/o_p_i_n_i_o_n_s_2026",
                    "Extension": "24725",
                    "PortalId": "161585",
                    "PageId": "310727",
                    "InstanceId": "23741",
                }
            ),
        }

        self.parameters = json.dumps(self.payload)

        self.request["headers"] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Juriscraper",
        }
        self.backscrape_year: int | None = None
        self.make_backscrape_iterable(kwargs)

    async def _download(self, request_dict=None):
        if self.test_mode_enabled():
            return await super()._download(request_dict)

        # prevents `parse` from downloading again when backscraping
        self.downloader_executed = True
        await self._request_url_post(self.url)
        self._post_process_response()
        return self._return_response_text_object()

    @staticmethod
    def extract_case_name_info(case_name):
        """Extracts docket number and cleans case name

        :param case_name: raw case name with docket number
        :return: (docket_number, clean_name)
        """
        # Match pattern: YYYY XX #### (4 digits year, 2 letters, 4 digits)
        # e.g. 2025 KW 0712, 2025 KM 0194, 2025 KA 0031, 2025 CW 0606, 2025 CJ 0045, 2025 CA 0022
        match = re.match(r"^(\d{4}\s[A-Z]{2}\s\d{4})\s+(.*)", case_name)
        if match:
            return match.group(1), match.group(2).strip()
        return None, case_name  # Return original name if no docket found

    @override
    def _process_html(self) -> None:
        json_data = self.html
        for item in json_data["d"]["DataObject"]:
            docket, clean_name = self.extract_case_name_info(item["Name"])
            case = {
                "name": clean_name,
                "url": item["DownloadLink"],
                "date": item["CreationDateString"],
                "docket": docket,
                "status": self.status,
            }
            if self.backscrape_year and self.archive_name_regex.search(
                clean_name
            ):
                # Writ actions and rehearing denials are 1 page orders
                if not docket or not self.archive_opinion_regex.search(
                    clean_name
                ):
                    continue
                case["name"] = self.placeholder_name
                case["date"] = f"{self.backscrape_year}/12/31"
                case["date_filed_is_approximate"] = True
            self.cases.append(case)

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Build the list of years to backscrape

        The source can't be queried by date: each archive page lists all the
        documents of the cases docketed on a year, so the years of the
        date range are used. Note that many opinions are decided the year
        after the case was docketed

        :param kwargs: may contain `backscrape_start` and `backscrape_end`
            in "%Y/%m/%d" format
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
        self.back_scrape_iterable = list(range(start.year, end.year + 1))

    @override
    async def _download_backwards(self, year: int) -> None:
        """Download the documents of the cases docketed on a year

        :param year: the year of the archive page
        :return: None
        """
        logger.info("Backscraping docket year %s", year)
        index = await self._get_html_tree_by_url(self.decisions_url)
        links = index.xpath(f"//a[normalize-space()='{year}']/@href")
        if not links:
            logger.error("lactapp_1: no archive page for year %s", year)
            return

        await self._request_url_get(links[0])
        self._post_process_response()
        response = self.request["response"]
        if not isinstance(response, httpx.Response):
            raise UnexpectedRequestResponseException
        page = response.text
        match = self.list_params_regex.search(page)
        if not match:
            logger.error("lactapp_1: no documents list on %s", links[0])
            return

        params, _ = json.JSONDecoder().raw_decode(page, match.end())
        self.payload = {
            "parentId": match.group("parent_id"),
            "Params": json.dumps(
                {key: params[key] for key in self.list_params_keys}
            ),
        }
        self.parameters = json.dumps(self.payload)
        self.backscrape_year = year
        self.html = await self._download()
        self._process_html()

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Get the decision date and the case name from the first page

        The documents of the archive pages are scraped with an approximate
        date and a placeholder name, so nothing is returned when the
        stamped date can't be read

        :param scraped_text: the document's text
        :return: a dictionary in the shape of Courtlistener's models
        """
        first_page = scraped_text[:3000]
        label = self.judgment_regex.search(first_page)
        if not label:
            return {}
        docket = self.docket_regex.search(first_page, 0, label.start("stamp"))
        if not docket:
            return {}

        for line in ("stamp", "below", "above"):
            stamp = re.sub(r"[^A-Za-z0-9]", "", label.group(line))
            match = self.stamp_regex.search(stamp)
            # A longer line is a sentence of the opinion, not a stamp
            if match and len(stamp) < 20:
                break
        else:
            return {}

        digits = match.group("day") + " " + match.group("year")
        digits = re.sub(r"[Oo]", "0", re.sub(r"[Il]", "1", digits))
        try:
            date_filed = datetime.strptime(
                f"{match.group('month')} {digits}", "%b %d %Y"
            ).date()
        except ValueError:
            return {}

        # Protects against a misread year
        if not 0 <= date_filed.year - int(docket.group()[:4]) <= 3:
            return {}

        result: ExtractedMetaData = {
            "OpinionCluster": {
                "date_filed": date_filed.isoformat(),
                "date_filed_is_approximate": False,
            }
        }

        caption_end = (
            label.start(line) if line == "above" else label.end("above")
        )
        if name := self.get_name_from_caption(first_page, docket, caption_end):
            result["OpinionCluster"]["case_name"] = name
            result["Docket"] = {"case_name": name}

        return result

    def get_name_from_caption(
        self, first_page: str, docket: re.Match[str], caption_end: int
    ) -> str:
        """Get the case name from the lines after the docket number

        The margins have OCR noise from signatures and stamps. The caption
        is centered, so only the text that shares columns with the docket
        number is used

        :param first_page: the first page of the document
        :param docket: the match of the docket number
        :param caption_end: the index of `first_page` where the caption ends
        :return: the case name, or an empty string if it is not reliable
        """
        line_start = first_page.rfind("\n", 0, docket.start()) + 1
        docket_end = docket.end() - line_start
        lines = first_page[line_start:caption_end].split("\n")
        number = next(
            (
                segment
                for segment in self.segment_regex.finditer(lines[0])
                if segment.end() >= docket_end
            ),
            None,
        )
        # Without a layout the noise can't be told apart from the caption
        if not number or number.start() == 0:
            return ""

        # Keeps the columns of the text that follows the docket number
        lines[0] = " " * docket_end + lines[0][docket_end:]
        caption = []
        for caption_line in lines:
            for segment in self.segment_regex.finditer(caption_line):
                # Text at the right can be a displaced part of the caption
                if segment.start() >= number.end():
                    return ""
                # Text at the left is noise of the margin
                if segment.end() > number.start():
                    caption.append(" ".join(segment.group().split()))

        names = self.consolidated_regex.split(" ".join(caption))
        name = next(filter(None, names), "").strip()
        if not self.clean_name_regex.fullmatch(
            name
        ) or not self.name_structure_regex.search(name):
            return ""

        return re.sub(r" (?:Versus|vs\.) ", " v. ", titlecase(name.upper()))
