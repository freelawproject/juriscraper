import itertools
from abc import ABC
from collections.abc import Mapping
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Any, ClassVar, Generic, Self, TypeVar, cast

from pydantic import (
    UUID4,
    AfterValidator,
    AliasPath,
    BaseModel,
    BeforeValidator,
    Field,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError
from pydantic_core.core_schema import ValidationInfo
from typing_extensions import override

from juriscraper.abstract_parser import LegacyParser
from juriscraper.lib.log_tools import make_default_logger
from juriscraper.lib.string_utils import CaseNameTweaker, harmonize
from juriscraper.state.common.acis.common import (
    PaginatedResultsParser,
    datetime_str_to_date_validator,
)
from juriscraper.state.docket import (
    DeserializableContext,
    Docket,
    DocketEntry,
    DocketTransfer,
    DocketType,
    Party,
    TransferDirection,
    TransferReason,
)

logger = make_default_logger()

cnt = CaseNameTweaker()

_CourtID = TypeVar("_CourtID", bound=StrEnum)


class OriginatingCase(BaseModel, Generic[_CourtID]):
    """
    A lower court case from which an appellate case originated.

    :ivar court_name: The name of the originating court.
    :ivar case_number: The case number in the originating court.
    :ivar court_id: Validated member of a CourtID StrEnum. Validation defined by subclasses.
    """

    court_name: str = Field(validation_alias="originatingCourtName")
    case_number: str = Field(
        validation_alias="originatingCaseNumber", default=""
    )
    court_id: _CourtID = Field(validation_alias="originatingCourtName")


def docket_type_raw_validator(
    value: object, info: ValidationInfo[object | None]
) -> tuple[str, str, str]:
    """
    Splits a ACIS "caseClassification" string into a category, type, sub type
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


_ACISOriginatingCase = TypeVar(
    "_ACISOriginatingCase", bound=OriginatingCase[Any]
)
_ACISEntry = TypeVar("_ACISEntry", bound=DocketEntry[Any])
_ACISParty = TypeVar("_ACISParty", bound=Party[Any])
_ACISArgument = TypeVar("_ACISArgument")
_ACISDocketNumber = TypeVar("_ACISDocketNumber", bound=str)
_ACISDocketType = TypeVar("_ACISDocketType", bound=DocketType)


class ACISCase(
    Docket[_ACISEntry, _ACISParty],
    ABC,
    Generic[
        _ACISOriginatingCase,
        _ACISEntry,
        _ACISParty,
        _ACISArgument,
        _ACISDocketNumber,
        _ACISDocketType,
    ],
):
    """
    Extension of the Docket data structure with ACIS-specific fields.

    :ivar case_uuid: The UUID of this case for use in API requests.
    :ivar docket_number: The case number assigned by the court.
    :ivar case_name: The case title, cleaned and harmonized.
    :ivar case_name_full: The case title derived from "caseCaption".
    :ivar case_name_short: The shortened case name derived from ``case_name_full``.
    :ivar closed_flag: Whether this case is closed.
    :ivar class_group_type: The case class group type name.
    :ivar class_group_type_id: ACIS internal integer ID of the case class
        group type.
    :ivar docket_type: The DocketType derived from the case classification.
    :ivar docket_type_raw: The docket type string as it appears in the
        "caseHeader.caseClassification" field, split into three parts (category,
        type, subtype) on the first two occurrences of " - ".
    :ivar classification_id: ACIS internal integer ID of the case classification.
    :ivar court_id: Juriscraper court ID.
    :ivar court_abbreviation: The ACIS abbreviation for the court (e.g. "1DCA").
    :ivar location: The location name within the court.
    :ivar location_id: ACIS internal integer ID of the location.
    :ivar date_filed: The date this case was filed.
    :ivar datetime_filed: The date and time this case was filed according to the API.
    :ivar case_group_flag: Whether this case is part of a case group. ``None`` if the API did not return a value.
    :ivar panel_flag: Whether a panel has been assigned to this case. ``None`` if the API did not return a value.
    :ivar originating_cases: Lower court cases from which this case originated.
    :ivar transfers: Transfers of this case between courts. Derived from
        ``originating_cases`` during validation unless supplied explicitly.
    :ivar entries: Docket entries filed in this case.
    :ivar parties: Parties in this case.
    :ivar arguments: Oral arguments associated with this case.
    """

    CourtID: ClassVar[type[StrEnum]]
    EXTERNAL_ID_MAP: ClassVar[Mapping[str, StrEnum]]

    case_uuid: UUID4 = Field(
        validation_alias=AliasPath("caseHeader", "caseInstanceUUID")
    )
    # ACIS API omits empty values from results, so we have to include a default here
    case_name: Annotated[str, AfterValidator(harmonize)] = Field(
        validation_alias=AliasPath("caseHeader", "caseTitle"), default=""
    )
    case_name_full: Annotated[str, AfterValidator(harmonize)] = Field(
        validation_alias=AliasPath("caseHeader", "caseCaption"),
        default_factory=lambda d: d["case_name"],
    )
    case_name_short: Annotated[
        str, AfterValidator(lambda s: cnt.make_case_name_short(s))
    ] = Field(
        validation_alias=AliasPath("caseHeader", "caseTitle"), default=""
    )
    closed_flag: bool = Field(
        validation_alias=AliasPath("caseHeader", "closedFlag")
    )
    class_group_type: str = Field(
        validation_alias=AliasPath("caseHeader", "caseClassGroupType"),
        default="",
    )
    class_group_type_id: int = Field(
        validation_alias=AliasPath("caseHeader", "caseClassGroupTypeID"),
        default=0,
    )
    classification_id: int | None = Field(
        validation_alias=AliasPath("caseHeader", "caseClassificationID"),
        default=None,
        frozen=True,
    )
    court_abbreviation: str = Field(
        validation_alias=AliasPath("caseHeader", "courtAbbreviation"),
        default="",
    )
    location: str = Field(
        validation_alias=AliasPath("caseHeader", "location"), default=""
    )
    location_id: int = Field(
        validation_alias=AliasPath("caseHeader", "locationID"), default=0
    )
    date_filed: Annotated[
        date,
        BeforeValidator(
            datetime_str_to_date_validator, json_schema_input_type=str
        ),
    ] = Field(validation_alias=AliasPath("caseHeader", "filedDate"))
    datetime_filed: datetime = Field(
        validation_alias=AliasPath("caseHeader", "filedDate")
    )
    case_group_flag: bool | None = Field(
        validation_alias=AliasPath("caseHeader", "caseGroupFlag"),
        default=None,
    )
    panel_flag: bool | None = Field(
        validation_alias=AliasPath("caseHeader", "panelFlag"), default=None
    )
    originating_cases: list[_ACISOriginatingCase] = Field(
        validation_alias=AliasPath("caseHeader", "originatingCourtCases"),
        default_factory=list,
    )
    docket_type_raw: Annotated[
        tuple[str, str, str],
        BeforeValidator(docket_type_raw_validator, json_schema_input_type=str),
    ] = Field(
        validation_alias=AliasPath("caseHeader", "caseClassification"),
        default=("", "", ""),
    )
    docket_type: _ACISDocketType = Field(
        validation_alias=AliasPath("caseHeader", "caseClassification")
    )
    docket_number: _ACISDocketNumber = Field(
        validation_alias=AliasPath("caseHeader", "caseNumber")
    )
    court_id: StrEnum = Field(
        validation_alias=AliasPath("caseHeader", "courtID")
    )
    transfers: list[DocketTransfer] = []
    entries: list[_ACISEntry] = []
    parties: list[_ACISParty] = []
    arguments: list[_ACISArgument] = []

    @model_validator(mode="after")
    def populate_transfers(self) -> Self:
        """Derives ``transfers`` from ``originating_cases`` if not supplied."""
        if "transfers" in self.model_fields_set:
            return self
        self.transfers = [
            DocketTransfer(
                direction=TransferDirection.INBOUND,
                reason=TransferReason.APPEAL,
                court_id=oc.court_id.value,
                docket_number=oc.case_number,
            )
            for oc in self.originating_cases
        ]
        return self

    @field_validator("court_id", mode="before")
    @classmethod
    def external_id_to_js_id_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> StrEnum:
        """
        Maps a state's external court ID to a value on the CourtID enum.

        :param value: External court ID as a string.
        :param info: Pydantic validation info.

        :return: Value on the CourtID enum.
        """
        if isinstance(info.context, DeserializableContext):
            if not isinstance(value, str):
                raise ValueError(
                    f"expected str, but got {type(value).__name__}."
                )
            return cls.CourtID(value)

        if not isinstance(value, str):
            raise ValueError(f"expected str, but got {type(value).__name__}.")
        i = value
        if i not in cls.EXTERNAL_ID_MAP:
            raise PydanticCustomError(
                "nevada_court_id",
                "Unrecognized Nevada court ID: {id}",
                {"id": i},
            )
        return cls.EXTERNAL_ID_MAP[i]


_ACISCase = TypeVar("_ACISCase", bound=ACISCase[Any, Any, Any, Any, Any, Any])


class ACISCaseListParser(
    PaginatedResultsParser[_ACISCase], ABC, Generic[_ACISCase]
):
    """Parser for ACIS case list API results."""

    endpoint: ClassVar[str] = "/courts/cms/cases/"


class ACISCaseInfoParser(LegacyParser[_ACISCase], ABC, Generic[_ACISCase]):
    """
    Parser for ACIS case info API results.

    :cvar endpoint: The API endpoint for fetching info about a specific case.
    """

    Model: ClassVar[type[ACISCase[Any, Any, Any, Any, Any, Any]]]
    endpoint: ClassVar[str] = "/courts/{court}/cms/cases/{case}"

    @override
    def _parse(self, i: str) -> _ACISCase:
        # Python doesn't want generics in ClassVars so there's no way to type cls.Model correctly
        return cast(_ACISCase, self.Model.model_validate_json(i))
