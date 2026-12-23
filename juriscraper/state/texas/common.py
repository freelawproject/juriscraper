import re
from collections.abc import Sequence
from datetime import date, datetime
from enum import StrEnum
from functools import cached_property
from itertools import chain
from typing import Literal, Never, TypedDict, TypeVar, final
from urllib.parse import parse_qs, urlparse

from lxml import html
from lxml.html import HtmlElement
from typing_extensions import ReadOnly, override

from juriscraper.abstract_parser import AbstractParser
from juriscraper.lib.html_utils import (
    clean_html,
    fix_links_but_keep_anchors,
    get_all_text,
    parse_table,
)
from juriscraper.lib.log_tools import make_default_logger
from juriscraper.lib.string_utils import (
    FILE_SIZE_RE,
    clean_string,
    clean_url,
    harmonize,
    size_string_to_bytes,
)

logger = make_default_logger()


class CourtType(StrEnum):
    """Standardized IDs for Texas court types."""

    SUPREME = "texas_final"
    APPELLATE = "texas_appellate"
    DISTRICT = "texas_district"
    PROBATE = "texas_probate"
    BUSINESS = "texas_business"
    COUNTY = "texas_county"
    MUNICIPAL = "texas_municipal"
    JUSTICE = "texas_justice"
    UNKNOWN = "texas_unknown"


class CourtID(StrEnum):
    """
    Standardized IDs for Texas courts. Created by prefixing "texas_" to the ID
    that TAMES uses. Used by consumers to deterministically identify courts.
    """

    UNKNOWN = "texas_unknown"
    SUPREME_COURT = "texas_cossup"
    COURT_OF_CRIMINAL_APPEALS = "texas_coscca"
    FIRST_COURT_OF_APPEALS = "texas_coa01"
    SECOND_COURT_OF_APPEALS = "texas_coa02"
    THIRD_COURT_OF_APPEALS = "texas_coa03"
    FOURTH_COURT_OF_APPEALS = "texas_coa04"
    FIFTH_COURT_OF_APPEALS = "texas_coa05"
    SIXTH_COURT_OF_APPEALS = "texas_coa06"
    SEVENTH_COURT_OF_APPEALS = "texas_coa07"
    EIGHTH_COURT_OF_APPEALS = "texas_coa08"
    NINTH_COURT_OF_APPEALS = "texas_coa09"
    TENTH_COURT_OF_APPEALS = "texas_coa10"
    ELEVENTH_COURT_OF_APPEALS = "texas_coa11"
    TWELFTH_COURT_OF_APPEALS = "texas_coa12"
    THIRTEENTH_COURT_OF_APPEALS = "texas_coa13"
    FOURTEENTH_COURT_OF_APPEALS = "texas_coa14"
    FIFTEENTH_COURT_OF_APPEALS = "texas_coa15"


# This is a subset of CourtID (ex-SUPREME_COURT, COURT_OF_CRIMINAL_APPEALS)
class CourtOfAppealsID(StrEnum):
    UNKNOWN = CourtID.UNKNOWN
    FIRST_COURT_OF_APPEALS = CourtID.FIRST_COURT_OF_APPEALS
    SECOND_COURT_OF_APPEALS = CourtID.SECOND_COURT_OF_APPEALS
    THIRD_COURT_OF_APPEALS = CourtID.THIRD_COURT_OF_APPEALS
    FOURTH_COURT_OF_APPEALS = CourtID.FOURTH_COURT_OF_APPEALS
    FIFTH_COURT_OF_APPEALS = CourtID.FIFTH_COURT_OF_APPEALS
    SIXTH_COURT_OF_APPEALS = CourtID.SIXTH_COURT_OF_APPEALS
    SEVENTH_COURT_OF_APPEALS = CourtID.SEVENTH_COURT_OF_APPEALS
    EIGHTH_COURT_OF_APPEALS = CourtID.EIGHTH_COURT_OF_APPEALS
    NINTH_COURT_OF_APPEALS = CourtID.NINTH_COURT_OF_APPEALS
    TENTH_COURT_OF_APPEALS = CourtID.TENTH_COURT_OF_APPEALS
    ELEVENTH_COURT_OF_APPEALS = CourtID.ELEVENTH_COURT_OF_APPEALS
    TWELFTH_COURT_OF_APPEALS = CourtID.TWELFTH_COURT_OF_APPEALS
    THIRTEENTH_COURT_OF_APPEALS = CourtID.THIRTEENTH_COURT_OF_APPEALS
    FOURTEENTH_COURT_OF_APPEALS = CourtID.FOURTEENTH_COURT_OF_APPEALS
    FIFTEENTH_COURT_OF_APPEALS = CourtID.FIFTEENTH_COURT_OF_APPEALS


COA_ORDINAL_MAP: dict[str, CourtOfAppealsID] = {
    "first": CourtOfAppealsID.FIRST_COURT_OF_APPEALS,
    "second": CourtOfAppealsID.SECOND_COURT_OF_APPEALS,
    "third": CourtOfAppealsID.THIRD_COURT_OF_APPEALS,
    "fourth": CourtOfAppealsID.FOURTH_COURT_OF_APPEALS,
    "fifth": CourtOfAppealsID.FIFTH_COURT_OF_APPEALS,
    "sixth": CourtOfAppealsID.SIXTH_COURT_OF_APPEALS,
    "seventh": CourtOfAppealsID.SEVENTH_COURT_OF_APPEALS,
    "eighth": CourtOfAppealsID.EIGHTH_COURT_OF_APPEALS,
    "ninth": CourtOfAppealsID.NINTH_COURT_OF_APPEALS,
    "tenth": CourtOfAppealsID.TENTH_COURT_OF_APPEALS,
    "eleventh": CourtOfAppealsID.ELEVENTH_COURT_OF_APPEALS,
    "twelfth": CourtOfAppealsID.TWELFTH_COURT_OF_APPEALS,
    "thirteenth": CourtOfAppealsID.THIRTEENTH_COURT_OF_APPEALS,
    "fourteenth": CourtOfAppealsID.FOURTEENTH_COURT_OF_APPEALS,
    "fifteenth": CourtOfAppealsID.FIFTEENTH_COURT_OF_APPEALS,
    "1st": CourtOfAppealsID.FIRST_COURT_OF_APPEALS,
    "2nd": CourtOfAppealsID.SECOND_COURT_OF_APPEALS,
    "3rd": CourtOfAppealsID.THIRD_COURT_OF_APPEALS,
    "4th": CourtOfAppealsID.FOURTH_COURT_OF_APPEALS,
    "5th": CourtOfAppealsID.FIFTH_COURT_OF_APPEALS,
    "6th": CourtOfAppealsID.SIXTH_COURT_OF_APPEALS,
    "7th": CourtOfAppealsID.SEVENTH_COURT_OF_APPEALS,
    "8th": CourtOfAppealsID.EIGHTH_COURT_OF_APPEALS,
    "9th": CourtOfAppealsID.NINTH_COURT_OF_APPEALS,
    "10th": CourtOfAppealsID.TENTH_COURT_OF_APPEALS,
    "11th": CourtOfAppealsID.ELEVENTH_COURT_OF_APPEALS,
    "12th": CourtOfAppealsID.TWELFTH_COURT_OF_APPEALS,
    "13th": CourtOfAppealsID.THIRTEENTH_COURT_OF_APPEALS,
    "14th": CourtOfAppealsID.FOURTEENTH_COURT_OF_APPEALS,
    "15th": CourtOfAppealsID.FIFTEENTH_COURT_OF_APPEALS,
}


def coa_name_to_court_id(coa_name: str) -> CourtOfAppealsID:
    """
    Takes in the name of a Texas Court of Appeals and returns the corresponding
    CourtID.

    :param coa_name: The name of the Court of Appeals, extracted from the
    docket page.

    :return: The CourtOfAppealsID corresponding to the given Court of Appeals name.
    """
    coa_name_parts = coa_name.split()
    if not coa_name_parts:
        return CourtOfAppealsID.UNKNOWN
    return COA_ORDINAL_MAP.get(
        coa_name_parts[0].lower(), CourtOfAppealsID.UNKNOWN
    )


class TexasAppealsCourt(TypedDict):
    """
    Schema for Texas appeals court details.

    :ivar case_number: The case number(s) of the appeals court case(s).
    :ivar case_url: The URL(s) to the appeals court case(s).
    :ivar disposition: The disposition of the appeals court case.
    :ivar opinion_cite: The opinion citation.
    :ivar district: The appeals court district.
    :ivar justice: The name of the appeals court judge.
    """

    case_number: list[str]
    case_url: list[str]
    disposition: str
    opinion_cite: str
    district: str
    court_id: CourtOfAppealsID
    justice: str


def _parse_appeals_court(tree: HtmlElement) -> TexasAppealsCourt:
    """
    Helper function to parse appeals court information and construct a
    `TexasAppealsCourt` instance. Used by `TexasSupremeCourtScraper` and
    `TexasCourtOfCriminalAppealsScraper`.

    :return: Extracted appeals court information.
    """
    container = tree.find(
        './/*[@id="ctl00_ContentPlaceHolder1_divCOAInfo"]/div/div/div[2]'
    )
    if container:
        info_container = container.find(
            './/*[@id="ctl00_ContentPlaceHolder1_pnlCOA"]'
        )
        # Texas gives the judge their own child element all to themselves for some
        # reason.
        judge_container = container.find(
            './/*[@id="ctl00_ContentPlaceHolder1_pnlCOAJudge"]'
        )
    else:
        info_container = None
        judge_container = None

    case_info_elements = [
        (row.find(".//*[1]"), row.find(".//*[2]"))
        for row in (list(info_container or ()) + list(judge_container or ()))
        if row is not None
    ]
    case_info = {
        clean_string(k.text_content()): v
        for k, v in case_info_elements
        if k is not None and v is not None
    }
    justice_node = case_info.get("COA Justice")

    case_url_nodes = case_info["COA Case"].findall(".//a")
    case_numbers = [clean_string(a.text_content()) for a in case_url_nodes]
    case_urls = [clean_url(a.get("href", "")) for a in case_url_nodes]
    if not case_numbers:
        fallback = clean_string(case_info["COA Case"].text_content())
        case_numbers: list[str] = [fallback] if fallback else []
        case_urls: list[str] = [""] if fallback else []
    district = clean_string(case_info["COA District"].text_content())
    return TexasAppealsCourt(
        case_number=case_numbers,
        case_url=case_urls,
        disposition=clean_string(case_info["Disposition"].text_content()),
        opinion_cite=clean_string(case_info["Opinion Cite"].text_content()),
        district=district,
        court_id=coa_name_to_court_id(district),
        justice=clean_string(
            justice_node.text_content() if justice_node is not None else ""
        ),
    )


class TexasCaseParty(TypedDict):
    """
    Schema for Texas case party details.

    This class is used as a utility to define the necessary attributes for a
    party and allow type hints.

    :ivar name: The name associated with the party.
    :ivar type: The type of the party (respondent, petitioner, etc.).
    :ivar representatives: A list of representatives associated with the party.
    """

    name: str
    type: str
    representatives: list[str]


class _TexasOriginatingCourtBase(TypedDict):
    """
    Schema for Texas Originating Court details.

    This class is a `TypedDict` that defines the schema for representing the
    original court to hear a case. This is typically a trial court, but in some
    cases is an appellate or even last resort court.

    The `judge`, `reporter`, and `punishment` attributes may be empty (most
    often the `punishment` field will be empty in civil cases), and it is up to
    the consumer to handle those cases.

    :ivar name: The name of the court.
    :ivar county: The county where the court is located.
    :ivar judge: The name of the presiding judge in the court.
    :ivar case: Specific case identification or name handled by this court.
    :ivar reporter: The name of the court reporter for the case.
    :ivar punishment: The punishment or outcome decided by the court in the
    case.
    """

    name: str
    county: str
    judge: str
    case: str
    reporter: str
    punishment: str


class TexasOriginatingAppellateCourt(_TexasOriginatingCourtBase):
    """
    Schema for Texas Originating Court details when that court is an appellate
    court.

    Includes the court ID for convenience.

    :ivar court_type: The type of court.
    :ivar court_id: The ID of the appellate court.
    """

    court_type: Literal[CourtType.APPELLATE]
    court_id: CourtOfAppealsID  # TODO: Match handling of `TexasOriginatingDistrictCourt.district` and replace `UNKNOWN` with `None`


class TexasOriginatingDistrictCourt(_TexasOriginatingCourtBase):
    """
    Schema for Texas Originating Court details when that court is a district
    court.

    :ivar court_type: The type of court.
    :ivar district: The district where the court is located. Will be `None` if
    the district could not be determined.
    """

    court_type: Literal[CourtType.DISTRICT]
    district: int | None


class TexasOriginatingOtherCourt(_TexasOriginatingCourtBase):
    """
    :ivar court_type: The type of court.
    """

    court_type: Literal[
        CourtType.SUPREME,
        CourtType.PROBATE,
        CourtType.BUSINESS,
        CourtType.COUNTY,
        CourtType.MUNICIPAL,
        CourtType.JUSTICE,
        CourtType.UNKNOWN,
    ]


TexasOriginatingCourt = (
    TexasOriginatingAppellateCourt
    | TexasOriginatingDistrictCourt
    | TexasOriginatingOtherCourt
)


SPACES_RE = re.compile(r"\s+")
DISTRICT_COURT_RE = re.compile(
    r"^(?:2nd\s|b-)?(\d{1,3}(?:\w{2})?|1-?A)\s?(?:Judicial)?(?:\sDistrict)?(?:\sCourt)?$",
    re.IGNORECASE,
)
BUSINESS_COURT_RE = re.compile(r"^Business\sCourt", re.IGNORECASE)
APPELLATE_COURT_RE = re.compile(
    r"\d{1,3}\w{2} Court of Appeals", re.IGNORECASE
)
DISTRICT_COURT_DISTRICT_RE = re.compile(r"^(\d+)\w*$")
NUMBERED_COURT_RE = re.compile(r"(?:no\.?|number)\s?(\d+)", re.IGNORECASE)


def _clean_court_name(name: str) -> str:
    """Takes in a trial court name from TAMES and normalizes it by:

    - Combining repeated whitespace characters into a single space,
    - Correcting misspellings,
    - Standardizing name variants, and
    - Expanding abbreviations.

    This dramatically reduces the number of variations that have to be handled
    when attempting to determine the court type later on. In experimentation,
    this method reduced the number of unique court names in TAMES from 1,123 to
    810.

    :param name: The court name from TAMES.
    :return: The normalized court name.
    """
    name = (
        SPACES_RE.sub(" ", name.replace(",", "").replace("#", " "))
        .lower()
        .strip()
    )
    # Terminate early if the name was only whitespace
    if not name:
        return name
    # Typos
    name = (
        name.replace("distrct", "district")
        .replace("judical", "judicial")
        .replace("distric ", "district ")
        .replace("disrict", "district")
        .replace("cpurt", "court")
    )
    name = NUMBERED_COURT_RE.sub(r"\1", name)
    # Abbreviations
    name = re.compile(r"(^|\s)jp($|\s)").sub(r"\1justice of the peace\2", name)
    name = re.compile(r"(^|\s)co\.?($|\s)").sub(r"\1county\2", name)
    name = re.compile(r"(^|\s)pr?ct\.?($|\s)").sub(r"\1precinct\2", name)
    name = re.compile(r"(^|\s)ct\.?($|\s)").sub(r"\1court\2", name)
    name = re.compile(r"(^|\s)crim\.?($|\s)").sub(r"\1criminal\2", name)
    name = re.compile(r"(^|\s)dist\.?($|\s)").sub(r"\1district\2", name)

    name = DISTRICT_COURT_RE.sub(r"\1 district court", name)

    return name.replace("1-a", "1a")


def _originating_court_name_to_type(name: str) -> CourtType:
    """Takes in a normalized trial court name from TAMES and returns a
    standardized type.

    :param name: The trial court name from TAMES.
    :return: The type of the originating court."""
    name = _clean_court_name(name)
    if not name:
        return CourtType.UNKNOWN
    if DISTRICT_COURT_RE.match(name):
        return CourtType.DISTRICT
    if BUSINESS_COURT_RE.match(name):
        return CourtType.BUSINESS
    if APPELLATE_COURT_RE.match(name):
        return CourtType.APPELLATE
    if "county" in name:
        return CourtType.COUNTY
    if "probate" in name:
        return CourtType.PROBATE
    if "justice" in name or "jp" in name:
        return CourtType.JUSTICE
    if "municipal" in name:
        return CourtType.MUNICIPAL
    if "dummy" in name or "unknown" in name:
        return CourtType.UNKNOWN
    # Special cases :)
    if name == "district court":
        # Thank you, Harris County!
        return CourtType.DISTRICT
    if name == "274th/421st district court":
        # All of these have trial court county set to Caldwell, which is in the jurisdiction of both the 274th and 421st district courts
        return CourtType.DISTRICT
    if name == "436th juvenile district court":
        return CourtType.DISTRICT
    if name == "437th criminal district court":
        return CourtType.DISTRICT
    if name == "100 n closner blvd 3rd fl":
        # Thank you, Hidalgo County!
        return CourtType.DISTRICT
    # Everything left over should be a county-level court
    return CourtType.COUNTY


def district_court_number_from_name(name: str) -> int | None:
    # TODO Handle edge-cases
    name = _clean_court_name(name)
    district_court_match = DISTRICT_COURT_RE.match(name)
    if district_court_match is None:
        return None
    district = district_court_match.group(1)
    if district == "1-a" or district == "1a":
        return 1
    district_court_district_match = DISTRICT_COURT_DISTRICT_RE.match(district)
    if district_court_district_match is None:
        return None
    return int(district_court_district_match.group(1))


class TexasCaseDocument(TypedDict):
    """
    Schema for Texas case document details.

    :ivar document_url: The URL of the document.
    :ivar media_id: The `media_id` parameter extracted from `document_url`.
    :ivar media_version_id: The `media_version_id` parameter extracted from
    `document_url`.
    :ivar description: The name of the document (may be empty).
    """

    document_url: str
    media_id: str
    media_version_id: str
    description: str
    file_size_bytes: int
    file_size_str: str


class TexasDocketEntry(TypedDict):
    """
    Schema for Texas docket entry details.

    :ivar date: The date of the docket entry.
    :ivar type: The type of the docket entry (e.g., "Notice of appeal
    received").
    :ivar attachments: Any documents associated with the docket entry.
    """

    date: date
    type: str
    attachments: list[TexasCaseDocument]


class TexasCaseEvent(TexasDocketEntry):
    """
    Extension of `TexasDocketEntry` to handle rows from the "Case Events"
    table.

    :ivar disposition: The value of the "Disposition" column (e.g., "Filing
    granted")
    """

    disposition: str


class TexasAppellateBrief(TexasDocketEntry):
    """
    Extension of `TexasDocketEntry` to handle rows from the "Appellate Briefs"
    table.

    :ivar description: The value of the "Description" column (e.g., "Relator")
    """

    description: str


class TexasCommonData(TypedDict):
    """
    Schema for data common to all Texas dockets.

    This class is a `TypedDict` that defines the schema for representing data
    common to all Texas dockets. It is used as a utility for safety and type
    hints.

    Supreme Court and Court of Criminal Appeals both have unique data and this
    will indicate if that data is present.
    :ivar docket_number: The docket number of the case.
    :ivar case_name: The shortened and normalized name of the case.
    :ivar case_name_full: The full name of the case.
    :ivar date_filed: The date the case was filed.
    :ivar case_type: The type of case.
    :ivar parties: A list of parties involved in the case and their associated
    representatives.
    :ivar originating_court: Information about the court a case originated from.
    :ivar case_events: A list of case events (e.g., filing of the case, notice
    of appeal received).
    :ivar appellate_briefs: A list of briefs filed in the case.
    """

    docket_number: str
    case_name: str
    case_name_full: str
    date_filed: date
    case_type: str
    parties: list[TexasCaseParty]
    originating_court: TexasOriginatingCourt
    case_events: ReadOnly[Sequence[TexasCaseEvent]]
    appellate_briefs: ReadOnly[Sequence[TexasAppellateBrief]]


# Regex to recognize numbers with (optional) commas every 3 digits.
NUMBER_RE_STR = r"\d{1,3}(?:,?\d{3})*"
DOCKET_NUMBER_REGEXES = [
    re.compile(r"\d{1,2}[bB]?-\d{2,4}"),  # Supreme Court
    re.compile(r"\d{4,5}"),  # Supreme Court (older writs)
    re.compile(r"[ABCD]-\d+"),  # Supreme Court (older cases)
    re.compile(r"\d{2}-\d{2}-(?:\d{5}|\d{4}[AB])-\w{2,3}"),  # Court of Appeals
    re.compile(r"PD-\d{3,4}-\d{2}"),  # Court of Criminal Appeals (petitions)
    re.compile(
        r"WR-" + NUMBER_RE_STR + r"(?:-\d{2,3})?"
    ),  # Court of Criminal Appeals (writs)
    re.compile(
        r"AP-" + NUMBER_RE_STR
    ),  # Court of Criminal Appeals (Appeal Case Type)
    re.compile(
        r"(B-3872A|A-\d{4}-A)"
    ),  # Oddly numbered cases that appear to be valid
]
# Specific docket numbers that appear to be bad data and should be ignored.
IGNORED_DOCKET_NUMBERS: set[str] = {
    "01-23-",
    "05-13-",
    "07-07-0MISC-CV",
    "07-07-0SHEP-CV",
    "100th DAY = 10",
    "14-95-01311-CR",
    "PD-912-91",
    "",
    "20-",
}


_CommonDataT = TypeVar("_CommonDataT")


class TexasCommonScraper(AbstractParser[_CommonDataT | dict[Never, Never]]):
    """
    A scraper for extracting data common to all Texas dockets (Supreme Court,
    Court of Criminal Appeals, and Court of Appeals).

    Extracts the following data:
    - Docket number
    - Date filed
    - Case type
    - Case parties (name, type, and representatives)
    - Trial court information (court name, county, judge, case number,
    reporter, and punishment)

    :ivar tree: The HTML tree of the docket page.
    :ivar events: The "Case Events" table data extracted with `parse_table`.
    :ivar briefs: The "Appellate Briefs" table data extracted with
    `parse_table`.
    :ivar is_valid: `True` if the HTML tree has been successfully parsed by
    calling `_parse_text`, `False` otherwise.
    """

    date_format = "%m/%d/%Y"
    base_url = "https://search.txcourts.gov"

    def __init__(self, court_id: str = CourtID.UNKNOWN.value) -> None:
        super().__init__(court_id)
        self.tree: HtmlElement | None = None
        self.events: dict[str, list[HtmlElement]] = {}
        self.briefs: dict[str, list[HtmlElement]] = {}
        self.case_data: dict[str, str] = {}
        self.is_valid: bool = False

    @override
    def _parse_text(self, text: str) -> None:
        """
        Takes in a string, cleans it, and parses it into an HTML tree. If the
        tree is parsed without raising an exception, the `is_valid` attribute
        is set to `True`.

        :param text: The raw HTML string.
        """
        self.tree = html.fromstring(clean_html(text))
        self.tree.rewrite_links(
            fix_links_but_keep_anchors, base_href=self.base_url
        )
        briefs_table = self.tree.find(
            './/table[@id="ctl00_ContentPlaceHolder1_grdBriefs_ctl00"]'
        )
        events_table = self.tree.find(
            './/table[@id="ctl00_ContentPlaceHolder1_grdEvents_ctl00"]'
        )
        if events_table is None:
            raise ValueError("Case events table not found.")
        if briefs_table is None:
            raise ValueError("Appellate briefs table not found.")
        self.events = parse_table(events_table)
        self.briefs = parse_table(briefs_table)
        case_data = self._extract_case_data()
        if case_data is None:
            raise ValueError("Case data not found.")
        self.case_data = case_data if case_data is not None else {}
        self.is_valid = True

    @final
    @property
    def _common_data(self) -> TexasCommonData | None:
        """
        Extract parsed data from an HTML tree. This property returns the
        `TexasCommonData`
        object.

        :raises ValueError: If the `_parse_text` method has not been called
        yet.

        :return: Parsed data.
        """
        if not self.is_valid:
            raise ValueError("HTML tree has not been parsed yet.")

        docket_number = self.docket_number
        if docket_number is None:
            return None

        originating_court = self._parse_originating_court()
        if originating_court is None:
            return None

        return TexasCommonData(
            docket_number=docket_number,
            date_filed=self._parse_date_filed(),
            case_type=self._parse_case_type(),
            parties=self.parties,
            originating_court=originating_court,
            case_events=self._parse_case_events(),
            appellate_briefs=self._parse_appellate_briefs(),
            case_name=self.case_name,
            case_name_full=self.case_name_full,
        )

    @cached_property
    def docket_number(self) -> str | None:
        """
        The docket number of the case.
        """
        return self._parse_docket_number()

    @staticmethod
    def _extract_case_data_name(name_element: HtmlElement) -> str:
        """
        Helper method used by _extract_case_data to clean the titles of entries
        in the case data table. First calls the clean_string method, then
        removes all characters that are not whitespace or alphanumeric and
        converts to lowercase.
        """
        name = get_all_text(name_element)
        return re.sub(r"[^\s\w]", "", clean_string(name)).lower()

    def _extract_case_data(self) -> dict[str, str] | None:
        """
        Helper method to extract the case information at the top of the page
        into a dictionary. After cleaning text, the keys are the text on the
        left of the table and the values are the text on the right. Will fail
        if `_parse_text` has not yet been called.

        :return: Dictionary containing the case information.
        """
        if self.tree is None:
            raise ValueError("_parse_text() must called first.")
        parent = self.tree.find('.//*[@id="case"]/..')
        if parent is None:
            logger.error("[court=%s] Unable to find case data", self.court_id)
            return None
        coa_parent = parent.find(
            './/*[@id="ctl00_ContentPlaceHolder1_COAOnly"]'
        )
        children = parent.iterfind('.//*[@class="row-fluid"]')

        if coa_parent is not None:
            children = chain(
                children, coa_parent.iterfind('.//*[@class="row-fluid"]')
            )

        children_elements = [
            (child.find(".//*[1]"), child.find(".//*[2]"))
            for child in children
        ]

        return {
            self._extract_case_data_name(k): clean_string(get_all_text(v))
            for k, v in children_elements
            if k is not None and v is not None
        }

    BUSINESS_AND_TITLE_STRIP_RE = re.compile(
        "|".join(
            [
                r"(?:(,\s+)?" + r"\.?".join(list(acronym)) + r"\.?)"
                for acronym in ["LLC", "MD", "PA", "Inc"]
            ]
        ),
        re.IGNORECASE,
    )

    def _find_party_in_case_name(self, party_name: str) -> tuple[int, int]:
        """
        Finds the start and end indices of the party name in the case name.

        Useful in instances where a name appears as "last, first" in the
        parties list and "first last" in the case name.

        :param party_name: The party name to search for.

        :return: Index of the party name in the case name.
        """
        party_name = harmonize(party_name).lower()
        party_name_parts = [part.strip() for part in party_name.split(",")]
        if len(party_name_parts) == 1:
            start = self.case_name_full.lower().find(party_name_parts[0])
            end = start + len(party_name_parts[0])
            return start, end
        # If there are two parts, this might be someone's name written as Last,
        # First
        if len(party_name_parts) == 2:
            # Try to find First Last
            maybe_first_last = f"{party_name_parts[1]} {party_name_parts[0]}"
            start = self.case_name_full.lower().find(maybe_first_last)
            if start >= 0:
                end = start + len(maybe_first_last)
                return start, end

            # There do not appear to be instances of a person's name written
            # as Last, First in the case name in TAMES, so we don't check for
            # that case.

        # If we failed to find the party name in the case name by treating
        # it as a person's name, assume that the comma indicates a list of
        # parties
        # Also split on " and " since party names may join multiple entities
        # with "and" (e.g., "Adolfo Rafael Vivas and Still American, LLC")
        expanded_parts = []
        for part in party_name_parts:
            expanded_parts.extend(
                p.strip() for p in part.split(" and ") if p.strip()
            )
        party_name_parts = expanded_parts
        # Strip out acronyms like LLC, MD, and PA so they don't clutter things
        party_name_parts = [
            part
            for part in party_name_parts
            if not self.BUSINESS_AND_TITLE_STRIP_RE.fullmatch(part)
        ]
        party_name_parts = [
            part.removeprefix("the ").strip() for part in party_name_parts
        ]
        if not party_name_parts:
            start = self.case_name_full.lower().find(party_name.lower())
            end = start + len(party_name) if start >= 0 else len(party_name)
            return start, end
        party_name_parts_indexed = [
            (self.case_name_full.lower().find(part), part)
            for part in party_name_parts
        ]

        party_name_parts_indexed.sort(key=lambda x: x[0])
        start = party_name_parts_indexed[0][0]
        end = party_name_parts_indexed[-1][0] + len(
            party_name_parts_indexed[-1][1]
        )
        return start, end

    def _make_short_party_name(
        self, name_part: str, parties: list[TexasCaseParty]
    ) -> str:
        """
        Creates a shortened version of the party name based on the given list
        of parties.

        Sometimes multiple parties to a case are listed in the same entry on
        TAMES so this method

        1. Chooses the shortest party name between the list of parties and the
        long case name (these are often different)
        2. Attempts to find and return the first party name in a string by
        splitting on semicolons. Some cases also list multiple parties in one
        entry separated by commas, but this is significantly more difficult to
        handle due to cases such as "lastname, firstname" and "company, LLC".

        :param name_part: The initial part of the case name to process.
        :param parties: A list of parties from which to determine the shortened
        name.

        :return: The shortened party name derived from the input parameters.
        """
        if len(parties) == 0:
            return name_part
        semi = name_part.find(";")
        if len(parties) == 1:
            if len(parties[0]["name"]) < len(name_part):
                return parties[0]["name"]
            if semi > 0:
                return name_part[:semi]
            return name_part
        if semi > 0:
            return name_part[:semi]
        party_indices = [
            self._find_party_in_case_name(party["name"]) for party in parties
        ]
        party_indices.sort(key=lambda x: x[0])
        try:
            start, end = next(
                indices for indices in party_indices if indices[0] >= 0
            )
        except StopIteration:
            return name_part
        return self.case_name_full[start:end]

    @cached_property
    def case_name_full(self) -> str:
        """
        The unshortened name of the case as it appears on TAMES.
        """
        name_part_1 = self.case_data["style"]
        name_part_2 = self.case_data["v"]
        if len(name_part_2) == 0:
            return harmonize(name_part_1)
        return harmonize(f"{name_part_1} v. {name_part_2}")

    @cached_property
    def case_name(self) -> str:
        """
        A (possibly) shortened version of the case name created using some
        heuristics. Useful to make cases easier to search and match.
        """
        name_part_1 = self.case_data["style"]
        name_part_2 = self.case_data["v"]
        if len(name_part_2) == 0:
            return harmonize(name_part_1)

        grouped_parties: dict[str, list[TexasCaseParty]] = {}
        for k, g in ((p["type"], p) for p in self.parties):
            if k in grouped_parties:
                grouped_parties[k].append(g)
            else:
                grouped_parties[k] = [g]

        first_parties = list(
            chain(
                grouped_parties.get("Petitioner", []),
                grouped_parties.get("Appellant", []),
            )
        )
        second_parties = list(
            chain(
                grouped_parties.get("Respondent", []),
                grouped_parties.get("Appellee", []),
            )
        )

        name_short_part_1 = self._make_short_party_name(
            name_part_1, first_parties
        )
        name_short_part_2 = self._make_short_party_name(
            name_part_2, second_parties
        )
        return harmonize(f"{name_short_part_1} v. {name_short_part_2}")

    @staticmethod
    def _validate_docket_number(docket_number: str) -> str | None:
        """
        Validates a docket number, returning `None` if the docket number is one
        we have manually ignored.

        :param docket_number: The docket number to validate.

        :return: The input docket number if it is valid or `None` if it is
            ignored.
        """
        if docket_number in IGNORED_DOCKET_NUMBERS:
            return None
        for docket_number_regex in DOCKET_NUMBER_REGEXES:
            if docket_number_regex.fullmatch(docket_number):
                return docket_number
        raise ValueError(
            f'Unrecognized docket number format: "{docket_number}"'
        )

    def _parse_docket_number(self) -> str | None:
        """
        Extracts and validates the docket number from the HTML tree. Will fail
        if `_parse_text` has not yet been called.

        :raises ValueError: If the docket number format is not recognized.

        :return: Docket number or `None` if the docket number is one we
            manually ignore.
        """
        docket_number = self.case_data["case"]
        return self._validate_docket_number(docket_number)

    def _parse_date_filed(self) -> date:
        """
        Extracts the date the case was filed from the HTML tree and parses it
        into a `datetime` object from mm/dd/yyyy format. Will fail if
        `_parse_text` has not yet been called.

        :return: Date filed
        """
        date_string = self.case_data["date filed"]
        return datetime.strptime(date_string, self.date_format).date()

    def _parse_case_type(self) -> str:
        """
        Extracts the case type from the HTML tree. Will fail if `_parse_text`
        has not yet been called.

        :return: Case Type
        """
        return self.case_data["case type"]

    @cached_property
    def parties(self) -> list[TexasCaseParty]:
        return self._parse_parties()

    def _parse_parties(self) -> list[TexasCaseParty]:
        """
        Extracts the parties from the HTML tree. Multiline entries in the
        "Representative" column will be treated as if each line is an
        individual representative for the relevant party. Will fail if
        `_parse_text` has not yet been called.

        :return: Parties
        """
        if self.tree is None:
            raise ValueError("_parse_text() must called first.")
        table = self.tree.find(
            './/table[@id="ctl00_ContentPlaceHolder1_grdParty_ctl00"]'
        )
        if table is None:
            logger.error(
                "[court=%s] Unable to find parties table", self.court_id
            )
            return []
        parties = parse_table(table)
        # Handle "no records" case where Party column has a placeholder but
        # other columns are empty
        if len(parties["PartyType"]) == 0:
            return []
        n_parties = len(parties["Party"])

        return [
            TexasCaseParty(
                name=clean_string(parties["Party"][i].text_content()),
                type=clean_string(parties["PartyType"][i].text_content()),
                representatives=[
                    clean_string(text)
                    for text in parties["Representative"][i].xpath(".//text()")
                ],
            )
            for i in range(n_parties)
        ]

    def _parse_originating_court(self) -> TexasOriginatingCourt | None:
        """
        Extracts the trial court info from the HTML tree. Will fail if
        `_parse_text` has not yet been called.

        :return: Trial court info.
        """
        if self.tree is None:
            raise ValueError("_parse_text() must called first.")
        info_panel = self.tree.find('.//*[@id="panelTrialCourtInfo"]/div[2]')
        if info_panel is None:
            logger.error("[court=%s] Unable to find info panel", self.court_id)
            return None

        fields_elements = [
            (child.find(".//*[1]"), child.find(".//*[2]"))
            for child in info_panel.iterchildren()
        ]
        fields = {
            clean_string(k.text_content()): clean_string(v.text_content())
            for k, v in fields_elements
            if k is not None and v is not None
        }

        court_name = fields.get("Court", "")
        county = fields.get("County", "")
        court_type = _originating_court_name_to_type(court_name)

        court_details = _TexasOriginatingCourtBase(
            name=court_name,
            county=county,
            judge=fields.get("Court Judge", ""),
            case=fields.get("Court Case", ""),
            reporter=fields.get("Reporter", ""),
            punishment=fields.get("Punishment", ""),
        )

        match court_type:
            case CourtType.APPELLATE:
                court_id = coa_name_to_court_id(court_name)
                return TexasOriginatingAppellateCourt(
                    name=court_details["name"],
                    court_type=court_type,
                    county=court_details["county"],
                    judge=court_details["judge"],
                    case=court_details["case"],
                    reporter=court_details["reporter"],
                    punishment=court_details["punishment"],
                    court_id=court_id,
                )
            case CourtType.DISTRICT:
                district = district_court_number_from_name(court_name)
                if district is None:
                    logger.error(
                        "[court=%s] Unable to find district number",
                        self.court_id,
                    )
                return TexasOriginatingDistrictCourt(
                    name=court_details["name"],
                    court_type=court_type,
                    county=court_details["county"],
                    judge=court_details["judge"],
                    case=court_details["case"],
                    reporter=court_details["reporter"],
                    punishment=court_details["punishment"],
                    district=district,
                )
            case (
                CourtType.SUPREME
                | CourtType.PROBATE
                | CourtType.BUSINESS
                | CourtType.COUNTY
                | CourtType.MUNICIPAL
                | CourtType.JUSTICE
                | CourtType.UNKNOWN
            ):
                return TexasOriginatingOtherCourt(
                    name=court_details["name"],
                    court_type=court_type,
                    county=court_details["county"],
                    judge=court_details["judge"],
                    case=court_details["case"],
                    reporter=court_details["reporter"],
                    punishment=court_details["punishment"],
                )

    @staticmethod
    def _parse_case_documents(cell: HtmlElement) -> list[TexasCaseDocument]:
        """
        Helper method to parse case documents for a given docket entry.

        Tries to find a table in the given cell and extracts the document URLs
        and names from it. If no table is found, returns an empty list.

        :param cell: The parent element containing the case documents.

        :return: List of case documents.
        """
        table = cell.find(".//table")
        if table is None:
            return []
        documents = parse_table(table)

        def case_document_from_row(
            link_cell: HtmlElement, description_cell: HtmlElement
        ) -> TexasCaseDocument | None:
            anchor = link_cell.find(".//a")
            if anchor is None:
                return None
            href = anchor.get("href")
            if href is None:
                return None
            url = clean_url(href)

            query = parse_qs(urlparse(url).query)
            media_id = query.get("MediaID", [])
            media_version_id = query.get("MediaVersionID", [])

            description = clean_string(description_cell.text_content())

            file_size_match = FILE_SIZE_RE.search(anchor.text_content())

            file_size_str = (
                file_size_match.group(0) if file_size_match is not None else ""
            )

            return TexasCaseDocument(
                document_url=clean_url(url),
                description=description,
                media_id=media_id[0] if len(media_id) > 0 else "",
                media_version_id=media_version_id[0]
                if len(media_version_id) > 0
                else "",
                file_size_str=file_size_str,
                file_size_bytes=size_string_to_bytes(file_size_str),
            )

        case_documents = [
            case_document_from_row(link, description)
            for (link, description) in zip(documents["0"], documents["1"])
        ]

        return [
            document for document in case_documents if document is not None
        ]

    def _parse_case_events(self) -> list[TexasCaseEvent]:
        """
        Extracts and parses case events.

        This method processes the "Case Events" table and produces a list of
        TexasCaseEvent objects. If the table is empty, an empty list is
        returned.

        :return: A list of parsed TexasCaseEvent objects.
        """
        # Works because when there are no entries, Texas places a single <td>
        # element, which will be parsed by parse_table as 1 entry in the first
        # column and 0 in all others.
        if len(self.events["Event Type"]) == 0:
            return []
        n = len(self.events["Date"])

        return [
            TexasCaseEvent(
                date=datetime.strptime(
                    clean_string(self.events["Date"][i].text_content()),
                    self.date_format,
                ).date(),
                type=clean_string(self.events["Event Type"][i].text_content()),
                attachments=self._parse_case_documents(
                    self.events["Document"][i]
                ),
                disposition=clean_string(
                    self.events["Disposition"][i].text_content()
                ),
            )
            for i in range(n)
        ]

    def _parse_appellate_briefs(self) -> list[TexasAppellateBrief]:
        """
        Extracts and parses appellate briefs.

        This method processes the "Appellate Briefs" table and produces a list
        of TexasAppellateBrief objects. If the table is empty, an empty list is
        returned.

        :return: A list of parsed TexasAppellateBrief objects.
        """
        # Works because when there are no entries, Texas places a single <td>
        # element, which will be parsed by parse_table as 1 entry in the first
        # column and 0 in all others.
        if len(self.briefs["Event Type"]) == 0:
            return []
        n = len(self.briefs["Date"])

        return [
            TexasAppellateBrief(
                date=datetime.strptime(
                    clean_string(self.briefs["Date"][i].text_content()),
                    self.date_format,
                ).date(),
                type=clean_string(self.briefs["Event Type"][i].text_content()),
                attachments=self._parse_case_documents(
                    self.briefs["Document"][i]
                ),
                description=clean_string(
                    self.briefs["Description"][i].text_content()
                ),
            )
            for i in range(n)
        ]
