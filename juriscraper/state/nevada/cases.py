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
from juriscraper.state.common.acis import ACISCase, CaseListParser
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
from juriscraper.state.nevada.arguments import NevadaArgument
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


# Values retrieved 2026-03-05
NEVADA_DOCKET_TYPE_MAP: dict[str, DocketType] = {}


def nevada_docket_type_validator(
    value: object, info: ValidationInfo[object | None]
) -> DocketType:
    """
    Validates and converts a Nevada case classification string to a
    DocketType enum value.

    The classification string is expected in the format
    "Category - Type - SubType", where the type component is looked up in
    NEVADA_DOCKET_TYPE_MAP.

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

    _case_category, case_type, _case_sub_type = parts[:3]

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
    
    raise NotImplementedError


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
) -> str:
    """
    Maps Nevada's external court ID to a value on the NevadaCourtID enum.

    :param value: Nevada external court ID as a string.
    :param info: Pydantic validation info.

    :return: Value on the NevadaCourtID enum.
    """
    if isinstance(info.context, DeserializableContext):
        if not isinstance(value, str):
            raise ValueError(f"expected str, but got {type(value).__name__}.")
        return value

    if not isinstance(value, str):
        raise ValueError(f"expected str, but got {type(value).__name__}.")
    i = value
    if i not in NEVADA_COURT_EXTERNAL_ID_MAP:
        raise PydanticCustomError(
            "nevada_court_id",
            "Unrecognized Nevada court ID: {id}",
            {"id": i},
        )
    return NEVADA_COURT_EXTERNAL_ID_MAP[i].value


class NevadaCase(
    ACISCase[
        NevadaOriginatingCase,
        DocketTransfer,
        NevadaDocketEntry,
        NevadaParty,
        NevadaArgument,
    ]
):
    """
    Extension of the Docket data structure with Nevada-specific fields.

    :ivar case_uuid: The UUID of this case for use in API requests.
    :ivar docket_number: The case number assigned by the court.
    :ivar case_name: The case title, cleaned and harmonized.
    :ivar case_name_full: The case title derived from "caseCaption".
    :ivar closed_flag: Whether this case is closed.
    :ivar class_group_type: The case class group type name.
    :ivar class_group_type_id: Nevada internal integer ID of the case class
        group type.
    :ivar docket_type: The DocketType derived from the case classification.
    :ivar docket_type_raw: The docket type string as it appears in the
        "caseHeader.caseClassification" field, split into three parts (category,
        type, subtype) on the first two occurrences of " - ".
    :ivar classification_id: Nevada internal integer ID of the case
        classification.
    :ivar court_id: Juriscraper court ID.
    :ivar court_abbreviation: The Nevada abbreviation for the court (e.g.
        "1DCA").
    :ivar location: The location name within the court.
    :ivar location_id: Nevada internal integer ID of the location.
    :ivar date_filed: The date this case was filed.
    :ivar datetime_filed: The date and time this case was filed according to
        the API.
    :ivar case_group_flag: Whether this case is part of a case group. ``None``
        if the API did not return a value.
    :ivar panel_flag: Whether a panel has been assigned to this case. ``None``
        if the API did not return a value.
    :ivar originating_cases: Lower court cases from which this case originated.
    :ivar transfers: Transfers of this case between courts.
    :ivar entries: Docket entries filed in this case.
    :ivar parties: Parties in this case.
    :ivar arguments: Oral arguments associated with this case.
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
    originating_cases: list[NevadaOriginatingCase] = Field(
        validation_alias=AliasPath("caseHeader", "originatingCourtCases"),
        default_factory=list,
    )
    transfers: list[DocketTransfer] = []
    entries: list[NevadaDocketEntry] = []
    parties: list[NevadaParty] = []
    arguments: list[NevadaArgument] = []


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
