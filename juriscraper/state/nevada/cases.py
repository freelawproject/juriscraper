import re
from collections.abc import Mapping
from re import Pattern
from typing import Annotated, ClassVar

from pydantic import AliasPath, BeforeValidator, Field
from pydantic_core.core_schema import ValidationInfo
from typing_extensions import override

from juriscraper.lib.log_tools import make_default_logger
from juriscraper.lib.string_utils import ordinal_to_int
from juriscraper.state.common.acis import (
    ACISCase,
    ACISCaseListParser,
    ACISHearing,
)
from juriscraper.state.common.acis.cases import (
    ACISCaseInfoParser,
    OriginatingCase,
)
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.docket import (
    DeserializableContext,
    DocketType,
)
from juriscraper.state.nevada.common import NevadaDocketNumber
from juriscraper.state.nevada.courts import (
    NevadaCourtID,
)
from juriscraper.state.nevada.docket_entries import NevadaDocketEntry
from juriscraper.state.nevada.issues import NevadaCaseIssue
from juriscraper.state.nevada.parties import NevadaParty

logger = make_default_logger()


# Values retrieved 2026-12-17
NEVADA_DOCKET_TYPE_MAP: dict[str, DocketType] = {
    "administrative agency": DocketType.ADMINISTRATIVE,
    "family law": DocketType.FAMILY,
    "general": DocketType.CIVIL,
    "judicial discipline": DocketType.CIVIL,
    "death penalty": DocketType.DEATH_APPEAL,
    "fast track": DocketType.CRIMINAL,
    "life": DocketType.CRIMINAL,
    "other": DocketType.UNASSIGNED,
    "civil": DocketType.CIVIL,
    "criminal": DocketType.CRIMINAL,
    "nrap 5": DocketType.CERTIFIED_QUESTION,
    "adkt": DocketType.ADMINISTRATIVE,
    "administrative other": DocketType.ADMINISTRATIVE,
    "bar admission": DocketType.BAR,
    "disability": DocketType.BAR,
    "discipline": DocketType.BAR,
    "reinstatement": DocketType.BAR,
    "scr 111": DocketType.BAR,
    "waive rule": DocketType.BAR,
}

NEVADA_PLACE_COURT_RE: Pattern[str] = re.compile(
    r"(.+)\s+(?:city|county|cnty|co)\b"
)


DIST_CT_LOCATION_RE = re.compile(r"(.+)\s+(co|county|city)\.?")


def originating_court_id_validator(
    value: object, info: ValidationInfo[object | None]
) -> NevadaCourtID:
    """
    Validates and converts a Nevada originating court name to a standardized
    Nevada court ID.

    :param value: Nevada originating court name.
    :param info: Pydantic validation info.

    :return: The corresponding CourtID enum value.
    """
    if isinstance(info.context, DeserializableContext):
        return NevadaCourtID(value)

    if not isinstance(value, str):
        raise ValueError(f"expected str, but got {type(value).__name__}.")
    court_name = value.lower().strip()

    if "district court" in court_name:
        ordinal = ordinal_to_int(court_name.split()[0])

        match ordinal:
            case 1:
                return NevadaCourtID.DISTRICT_1
            case 2:
                return NevadaCourtID.DISTRICT_2
            case 3:
                return NevadaCourtID.DISTRICT_3
            case 4:
                return NevadaCourtID.DISTRICT_4
            case 5:
                return NevadaCourtID.DISTRICT_5
            case 6:
                return NevadaCourtID.DISTRICT_6
            case 7:
                return NevadaCourtID.DISTRICT_7
            case 8:
                return NevadaCourtID.DISTRICT_8
            case 9:
                return NevadaCourtID.DISTRICT_9
            case 10:
                return NevadaCourtID.DISTRICT_10
            case 11:
                return NevadaCourtID.DISTRICT_11
            case _:
                raise ValueError(
                    f"Unrecognized Nevada district court (district {ordinal})"
                )

    if (m := DIST_CT_LOCATION_RE.match(court_name)) is not None:
        city = m[2] == "city"

        match m[1].strip():
            case "carson" if city:
                return NevadaCourtID.DISTRICT_1
            case "storey":
                return NevadaCourtID.DISTRICT_1
            case "washoe":
                return NevadaCourtID.DISTRICT_2
            case "lyon":
                return NevadaCourtID.DISTRICT_3
            case "elko":
                return NevadaCourtID.DISTRICT_4
            case "esmeralda" | "nye":
                return NevadaCourtID.DISTRICT_5
            case "humboldt":
                return NevadaCourtID.DISTRICT_6
            case "eureka" | "lincoln" | "white pine":
                return NevadaCourtID.DISTRICT_7
            case "clark":
                return NevadaCourtID.DISTRICT_8
            case "douglas":
                return NevadaCourtID.DISTRICT_9
            case "churchill":
                return NevadaCourtID.DISTRICT_10
            case "pershing" | "lander" | "mineral":
                return NevadaCourtID.DISTRICT_11
            case _:
                raise ValueError(
                    f"Unrecognized Nevada district court {court_name!r}"
                )

    # Check these before the place name, since they may also name a county.
    if "municipal" in court_name:
        return NevadaCourtID.MUNICIPAL

    if "justice" in court_name:
        return NevadaCourtID.JUSTICE_COURT

    if (m := NEVADA_PLACE_COURT_RE.match(court_name)) is not None:
        match m[1]:
            case "carson" | "storey":
                return NevadaCourtID.DISTRICT_1
            case "washoe":
                return NevadaCourtID.DISTRICT_2
            case "lyon":
                return NevadaCourtID.DISTRICT_3
            case "elko":
                return NevadaCourtID.DISTRICT_4
            case "esmeralda" | "nye":
                return NevadaCourtID.DISTRICT_5
            case "humboldt":
                return NevadaCourtID.DISTRICT_6
            case "eureka" | "lincoln" | "white pine":
                return NevadaCourtID.DISTRICT_7
            case "clark":
                return NevadaCourtID.DISTRICT_8
            case "douglas":
                return NevadaCourtID.DISTRICT_9
            case "churchill":
                return NevadaCourtID.DISTRICT_10
            case "pershing" | "lander" | "mineral":
                return NevadaCourtID.DISTRICT_11
            case _:
                raise ValueError(
                    f"Unable to determine district of Nevada court: {court_name!r}"
                )

    if "supreme" in court_name:
        return NevadaCourtID.SUPREME_COURT

    raise ValueError(f"Unrecognized Nevada originating court: {court_name!r}")


OriginatingNevadaCourtID = Annotated[
    NevadaCourtID,
    BeforeValidator(
        originating_court_id_validator, json_schema_input_type=str
    ),
]


class NevadaOriginatingCase(OriginatingCase[OriginatingNevadaCourtID]):
    """A lower court case from which a Nevada appellate case originated."""


def docket_type_validator(
    value: object, info: ValidationInfo[object | None]
) -> DocketType:
    """
    Validates and converts a Nevada case classification string to a
    DocketType enum value.

    The classification string is expected in the format
    "Category - Type - SubType", where the type component is looked up in
    NEVADA_DOCKET_TYPE_MAP. If the type component is "other"
    the docket type will be decided based on the category string.

    :param value: Nevada case classification string.
    :param info: Pydantic validation info.

    :return: The corresponding DocketType enum value.
    """
    if isinstance(info.context, DeserializableContext):
        return DocketType(value)

    if not isinstance(value, str):
        raise ValueError(f"expected string, but got {type(value).__name__}.")
    # None of the middle components in classification strings contained dashes
    # when this scraper was created.
    parts = [p.strip().lower() for p in value.split(" - ", maxsplit=2)]
    if len(parts) < 3:
        logger.error("Invalid Nevada docket type format: %s", value)
        return DocketType.UNASSIGNED

    case_category, case_type, _case_sub_type = parts[:3]

    if case_type == "other":
        if case_category == "criminal appeal":
            return DocketType.CRIMINAL
        if case_category == "administrative":
            return DocketType.ADMINISTRATIVE
        if case_category == "bar matter":
            return DocketType.BAR

    if case_type not in NEVADA_DOCKET_TYPE_MAP:
        logger.error("Unrecognized Nevada docket type: %s", case_type)
        return DocketType.UNASSIGNED

    return NEVADA_DOCKET_TYPE_MAP[case_type]


ValidatedNevadaDocketType = Annotated[
    DocketType,
    BeforeValidator(docket_type_validator, json_schema_input_type=str),
]


class NevadaCase(
    ACISCase[
        NevadaOriginatingCase,
        NevadaDocketEntry,
        NevadaParty,
        # Nevada does not appear to use the hearings endpoint
        ACISHearing,
        NevadaDocketNumber,
        ValidatedNevadaDocketType,
    ]
):
    """Extension of the Docket data structure with Nevada-specific fields and validation."""

    CourtID: ClassVar[type[NevadaCourtID]] = NevadaCourtID
    EXTERNAL_ID_MAP: ClassVar[Mapping[str, NevadaCourtID]] = {
        "1": NevadaCourtID.SUPREME_COURT,
        "2": NevadaCourtID.COA,
    }
    issues: list[NevadaCaseIssue] = Field(
        validation_alias=AliasPath("caseHeader", "caseIssues"),
        default_factory=list,
    )


class NevadaCaseListParser(ACISCaseListParser[NevadaCase]):
    """Parser for Nevada case list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaCase]:
        return PaginatedResultsPage[NevadaCase].model_validate_json(i)


class NevadaCaseInfoParser(ACISCaseInfoParser[NevadaCase]):
    """Parser for Nevada case info API results."""

    Model: ClassVar[type[NevadaCase]] = NevadaCase
