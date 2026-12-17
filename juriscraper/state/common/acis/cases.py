from abc import ABC
from datetime import date, datetime
from typing import Annotated, Any, ClassVar, Generic, TypeVar

from pydantic import (
    UUID4,
    AfterValidator,
    AliasPath,
    BaseModel,
    BeforeValidator,
    Field,
)

from juriscraper.lib.log_tools import make_default_logger
from juriscraper.lib.string_utils import CaseNameTweaker, harmonize
from juriscraper.state.common.acis.common import (
    PaginatedResultsParser,
    datetime_str_to_date_validator,
)
from juriscraper.state.docket import Docket, DocketEntry, DocketTransfer, Party

logger = make_default_logger()

cnt = CaseNameTweaker()


class OriginatingCase(BaseModel):
    """
    A lower court case from which an appellate case originated.

    :ivar court_name: The name of the originating court.
    :ivar case_number: The case number in the originating court.
    """

    court_name: str = Field(validation_alias="originatingCourtName")
    case_number: str = Field(
        validation_alias="originatingCaseNumber", default=""
    )


_ACISOriginatingCase = TypeVar("_ACISOriginatingCase", bound=OriginatingCase)
_ACISTransfer = TypeVar("_ACISTransfer", bound=DocketTransfer)
_ACISEntry = TypeVar("_ACISEntry", bound=DocketEntry[Any])
_ACISParty = TypeVar("_ACISParty", bound=Party[Any])
_ACISArgument = TypeVar("_ACISArgument")


class ACISCase(
    Docket[_ACISTransfer, _ACISEntry, _ACISParty],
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
    transfers: list[_ACISTransfer] = []
    entries: list[_ACISEntry] = []
    parties: list[_ACISParty] = []
    arguments: list[_ACISArgument] = []


_ACISCase = TypeVar("_ACISCase", bound=ACISCase[Any, Any, Any, Any, Any])


class CaseListParser(
    PaginatedResultsParser[_ACISCase], ABC, Generic[_ACISCase]
):
    """Parser for ACIS case list API results."""

    endpoint: ClassVar[str] = "/courts/cms/cases/"
