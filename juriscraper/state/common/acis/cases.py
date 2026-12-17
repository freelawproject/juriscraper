import itertools
from abc import ABC, abstractmethod
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Any, ClassVar, Generic, TypeVar

from pydantic import (
    UUID4,
    AfterValidator,
    AliasPath,
    BaseModel,
    BeforeValidator,
    Field,
    field_validator,
)
from pydantic_core.core_schema import ValidationInfo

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
)

logger = make_default_logger()

cnt = CaseNameTweaker()

_CourtID = TypeVar("_CourtID", bound=StrEnum)


class OriginatingCase(BaseModel, ABC, Generic[_CourtID]):
    """
    A lower court case from which an appellate case originated.

    :ivar court_name: The name of the originating court.
    :ivar case_number: The case number in the originating court.
    """

    court_name: str = Field(validation_alias="originatingCourtName")
    case_number: str = Field(
        validation_alias="originatingCaseNumber", default=""
    )
    court_id: _CourtID = Field(validation_alias="originatingCourtName")

    @classmethod
    @abstractmethod
    def court_id_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> _CourtID: ...

    @field_validator("court_id", mode="before", json_schema_input_type=str)
    @classmethod
    def _court_id_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> _CourtID:
        return cls.court_id_validator(value, info)


def docket_type_raw_validator(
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


_ACISOriginatingCase = TypeVar(
    "_ACISOriginatingCase", bound=OriginatingCase[Any]
)
_ACISTransfer = TypeVar("_ACISTransfer", bound=DocketTransfer)
_ACISEntry = TypeVar("_ACISEntry", bound=DocketEntry[Any])
_ACISParty = TypeVar("_ACISParty", bound=Party[Any])
_ACISArgument = TypeVar("_ACISArgument")


class ACISCase(
    Docket[_ACISTransfer, _ACISEntry, _ACISParty],
    ABC,
    Generic[
        _ACISOriginatingCase,
        _ACISTransfer,
        _ACISEntry,
        _ACISParty,
        _ACISArgument,
    ],
):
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
    docket_type: DocketType = Field(
        validation_alias=AliasPath("caseHeader", "caseClassification")
    )
    docket_number: str = Field(
        validation_alias=AliasPath("caseHeader", "caseNumber")
    )
    court_id: str = Field(validation_alias=AliasPath("caseHeader", "courtID"))
    transfers: list[_ACISTransfer] = []
    entries: list[_ACISEntry] = []
    parties: list[_ACISParty] = []
    arguments: list[_ACISArgument] = []

    @classmethod
    @abstractmethod
    def external_id_to_js_id_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> str: ...

    @field_validator("court_id", mode="before", json_schema_input_type=str)
    @classmethod
    def _external_id_to_js_id_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> str:
        return cls.external_id_to_js_id_validator(value, info)

    @classmethod
    @abstractmethod
    def docket_type_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> DocketType: ...

    @field_validator("docket_type", mode="before", json_schema_input_type=str)
    @classmethod
    def _docket_type_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> DocketType:
        return cls.docket_type_validator(value, info)

    @classmethod
    @abstractmethod
    def docket_number_validator(
        cls, value: str
    ) -> str: ...

    @field_validator("docket_number", mode="after")
    @classmethod
    def _docket_number_validator(
        cls, value: str
    ) -> str:
        return cls.docket_number_validator(value)


_ACISCase = TypeVar("_ACISCase", bound=ACISCase[Any, Any, Any, Any, Any])


class CaseListParser(
    PaginatedResultsParser[_ACISCase], ABC, Generic[_ACISCase]
):
    """Parser for ACIS case list API results."""

    endpoint: ClassVar[str] = "/courts/cms/cases/"
