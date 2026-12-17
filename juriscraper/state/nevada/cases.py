import itertools
from typing import Annotated, ClassVar

from pydantic import (
    AfterValidator,
    AliasPath,
    BeforeValidator,
    Field,
)
from pydantic_core import PydanticCustomError
from pydantic_core.core_schema import ValidationInfo
from typing_extensions import override

from juriscraper.abstract_parser import LegacyParser
from juriscraper.lib.log_tools import make_default_logger
from juriscraper.lib.string_utils import ordinal_to_int
from juriscraper.state.common.acis import ACISCase, ACISHearing, CaseListParser
from juriscraper.state.common.acis.cases import OriginatingCase
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.docket import (
    DeserializableContext,
    DocketTransfer,
    DocketType,
    TransferDirection,
    TransferReason,
)
from juriscraper.state.nevada.common import (
    nevada_docket_number_validator,
)
from juriscraper.state.nevada.courts import (
    NEVADA_COURT_EXTERNAL_ID_MAP,
    NevadaCourtID,
)
from juriscraper.state.nevada.docket_entries import NevadaDocketEntry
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


def nevada_docket_type_validator(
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


def nevada_docket_type_raw_validator(
    value: object, info: ValidationInfo[object | None]
) -> tuple[str, str, str]:
    """
    Splits a Nevada "caseClassification" string into a category, type, sub type
    tuple. Missing components will be filled with empty strings.

    :param value: Nevada "caseClassification" string.
    :param info: Pydantic validation info.

    :return: The split tuple.
    """
    if isinstance(info.context, DeserializableContext):
        if not isinstance(value, list):
            raise ValueError(f"expected list, but got {type(value).__name__}.")
        entries: list[object] = [*value]
        if not all(isinstance(e, str) for e in entries):
            types = {type(e).__name__ for e in entries}
            raise ValueError(
                f"expected list[str], but got list[{' | '.join(types)}]."
            )
        if len(value) < 3:
            logger.error("Invalid Nevada docket type format: %s", value)

        parts = list(
            itertools.islice(itertools.chain(value, itertools.repeat("")), 3)
        )
        return parts[0], parts[1], parts[2]

    if not isinstance(value, str):
        raise ValueError(f"expected str, but got {type(value).__name__}.")
    parts = value.split(" - ", maxsplit=2)
    # No need to log error here because `nevada_docket_type_validator` already
    # does.
    while len(parts) < 3:
        parts.append("")
    return parts[0], parts[1], parts[2]


def nevada_originating_court_id_validator(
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

    if "judicial district court" in court_name:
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
                    f"Unrecognized Nevada district court (district {ordinal}"
                )

    if "municipal" in court_name or "justice" in court_name:
        return NevadaCourtID.JUSTICE_COURT

    if "supreme" in court_name:
        return NevadaCourtID.SUPREME_COURT

    raise ValueError(f"Unrecognized Nevada originating court: {court_name!r}")


class NevadaOriginatingCase(OriginatingCase):
    """
    A lower court case from which a Nevada appellate case originated.

    :ivar court_id: Juriscraper court identifier. Will be aggregated in most
        cases due to the impracticality of creating an enum entry for every
        circuit and county court.
    :ivar case_number: The case number in the originating court.
    """

    court_id: Annotated[
        NevadaCourtID,
        BeforeValidator(
            nevada_originating_court_id_validator, json_schema_input_type=str
        ),
    ] = Field(validation_alias="originatingCourtName")


def nevada_external_id_to_js_id_validator(
    value: object, info: ValidationInfo[object | None]
) -> NevadaCourtID:
    """
    Maps Nevada's external court ID to a value on the NevadaCourtID enum.

    :param value: Nevada external court ID as a string.
    :param info: Pydantic validation info.

    :return: Value on the NevadaCourtID enum.
    """
    if isinstance(info.context, DeserializableContext):
        if not isinstance(value, str):
            raise ValueError(f"expected str, but got {type(value).__name__}.")
        return NevadaCourtID(value)

    if not isinstance(value, str):
        raise ValueError(f"expected str, but got {type(value).__name__}.")
    i = value
    if i not in NEVADA_COURT_EXTERNAL_ID_MAP:
        raise PydanticCustomError(
            "nevada_court_id",
            "Unrecognized Nevada court ID: {id}",
            {"id": i},
        )
    return NEVADA_COURT_EXTERNAL_ID_MAP[i]


class NevadaCase(
    ACISCase[
        NevadaOriginatingCase,
        DocketTransfer,
        NevadaDocketEntry,
        NevadaParty,
        # Nevada does not appear to use the hearings endpoint
        ACISHearing,
    ]
):
    """
    Extension of the Docket data structure with Nevada-specific fields.

    :ivar docket_number: The case number assigned by the court.
    :ivar docket_type: The DocketType derived from the case classification.
    :ivar docket_type_raw: The docket type string as it appears in the
        "caseHeader.caseClassification" field, split into three parts (category,
        type, subtype) on the first two occurrences of " - ".
    :ivar court_id: Juriscraper court ID.
    """

    docket_number: Annotated[
        str, AfterValidator(nevada_docket_number_validator)
    ] = Field(validation_alias=AliasPath("caseHeader", "caseNumber"))
    docket_type: Annotated[
        DocketType,
        BeforeValidator(
            nevada_docket_type_validator, json_schema_input_type=str
        ),
    ] = Field(validation_alias=AliasPath("caseHeader", "caseClassification"))
    docket_type_raw: Annotated[
        tuple[str, str, str],
        BeforeValidator(
            nevada_docket_type_raw_validator, json_schema_input_type=str
        ),
    ] = Field(
        validation_alias=AliasPath("caseHeader", "caseClassification"),
        default=("", "", ""),
    )
    court_id: Annotated[
        str,
        BeforeValidator(
            nevada_external_id_to_js_id_validator, json_schema_input_type=str
        ),
    ] = Field(validation_alias=AliasPath("caseHeader", "courtID"))


class NevadaCaseListParser(CaseListParser[NevadaCase]):
    """Parser for Nevada case list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaCase]:
        return PaginatedResultsPage[NevadaCase].model_validate_json(i)


class NevadaCaseInfoParser(LegacyParser[NevadaCase]):
    """
    Parser for Nevada case info API results.

    :cvar endpoint: The API endpoint for fetching info about a specific case.
    """

    endpoint: ClassVar[str] = "/courts/{court}/cms/cases/{case}"

    @staticmethod
    def populate_transfers(case: NevadaCase) -> None:
        """Populates the ``transfers`` field of a case inplace."""
        case.transfers = [
            DocketTransfer(
                direction=TransferDirection.INBOUND,
                reason=TransferReason.APPEAL,
                court_id=oc.court_id.value,
                docket_number=oc.case_number,
            )
            for oc in case.originating_cases
        ]

    @override
    def _parse(self, i: str) -> NevadaCase:
        flc = NevadaCase.model_validate_json(i)
        # I would prefer to use Pydantic's computed_field decorator for this,
        # but type checkers complain if I do so alas.
        self.populate_transfers(flc)
        return flc
