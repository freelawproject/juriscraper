from abc import ABC
from collections.abc import Mapping
from datetime import date, datetime
from typing import Annotated, Any, ClassVar, Generic, TypeVar

from pydantic import (
    UUID4,
    AliasPath,
    BeforeValidator,
    Field,
    field_validator,
)
from pydantic_core.core_schema import ValidationInfo

from juriscraper.lib.log_tools import make_default_logger
from juriscraper.state.common.acis.common import (
    PaginatedResultsParser,
    datetime_str_to_date_validator,
)
from juriscraper.state.docket import (
    DeserializableContext,
    DocketEntry,
    DocketEntryType,
    Document,
)

logger = make_default_logger()

_CaseActor = TypeVar("_CaseActor")
_Document = TypeVar("_Document", bound=Document)


class ACISDocketEntry(
    DocketEntry[_Document],
    Generic[_Document, _CaseActor],
):
    """
    Extension of the DocketEntry data structure with ACIS-specific fields.

    :ivar docket_entry_uuid: The UUID of this docket entry for use in API requests.
    :ivar date_filed: The date this entry was filed.
    :ivar datetime_filed: The date and time this entry was filed according to
        the ACIS API.
    :ivar entry_type_raw: The entry type string as it appears in the API
        response.
    :ivar entry_type_id: ACIS internal integer ID of the entry type.
    :ivar entry_subtype: The name of the entry subtype.
    :ivar entry_subtype_id: Florida internal integer ID of the entry subtype.
    :ivar entry_name: The name of the docket entry.
    :ivar date_submitted: The date this entry was submitted.
    :ivar entry_status: The status of this docket entry.
    :ivar entry_status_id: Florida internal integer ID of the entry status.
    :ivar entry_description: A description of the docket entry.
    :ivar official: Purpose unclear. Whether this is an official court entry?
    :ivar document_count: The number of documents attached to this entry.
    :ivar secured_document: Whether the documents are secured.
    :ivar security_1: Security flag 1.
    :ivar security_2: Security flag 2.
    :ivar security_3: Security flag 3.
    :ivar security_4: Security flag 4.
    :ivar security_5: Security flag 5.
    :ivar outcome_status: The outcome status of this docket entry (e.g.
        "Granted"). Only present for entries involving judicial determinations.
    :ivar outcome_status_id: ACIS internal integer ID of the outcome status.
    :ivar composite_security: Unclear. Whether any security flags are active?
    :ivar submitted_by: The actors who submitted this entry.
    :ivar entry_type: The DocketEntryType derived from the entry type string.
    :ivar attachments: Documents attached to this entry.
    """

    DOCKET_ENTRY_TYPE_MAP: ClassVar[Mapping[str, DocketEntryType]]

    docket_entry_uuid: UUID4 = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryUUID")
    )
    date_filed: Annotated[
        date,
        BeforeValidator(
            datetime_str_to_date_validator, json_schema_input_type=str
        ),
    ] = Field(validation_alias=AliasPath("docketEntryHeader", "filedDate"))
    datetime_filed: datetime = Field(
        validation_alias=AliasPath("docketEntryHeader", "filedDate")
    )
    entry_type_raw: str = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryType"),
    )
    entry_type_id: int = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryTypeID")
    )
    entry_subtype: str = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntrySubType")
    )
    entry_subtype_id: int = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntrySubTypeID")
    )
    entry_name: str = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryName"),
        default="",
    )
    date_submitted: datetime = Field(
        validation_alias=AliasPath("docketEntryHeader", "submittedDate")
    )
    entry_status: str = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryStatus")
    )
    entry_status_id: int = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryStatusID")
    )
    entry_description: str = Field(
        validation_alias=AliasPath(
            "docketEntryHeader", "docketEntryDescription"
        ),
        default="",
    )
    official: bool = Field(
        validation_alias=AliasPath("docketEntryHeader", "official")
    )
    document_count: int = Field(
        validation_alias=AliasPath("docketEntryHeader", "documentCount"),
        default=0,
    )
    secured_document: bool = Field(
        validation_alias=AliasPath("docketEntryHeader", "securedDocument")
    )
    security_1: bool = Field(
        validation_alias=AliasPath("docketEntryHeader", "security1")
    )
    security_2: bool = Field(
        validation_alias=AliasPath("docketEntryHeader", "security2")
    )
    security_3: bool = Field(
        validation_alias=AliasPath("docketEntryHeader", "security3")
    )
    security_4: bool = Field(
        validation_alias=AliasPath("docketEntryHeader", "security4")
    )
    security_5: bool = Field(
        validation_alias=AliasPath("docketEntryHeader", "security5")
    )
    outcome_status: str = Field(
        validation_alias=AliasPath("docketEntryHeader", "outcomeStatus"),
        default="",
    )
    outcome_status_id: int = Field(
        validation_alias=AliasPath("docketEntryHeader", "outcomeStatusID"),
        default=0,
    )
    composite_security: bool = Field(
        validation_alias=AliasPath("docketEntryHeader", "compositeSecurity")
    )
    submitted_by: list[_CaseActor] = Field(
        validation_alias="submittedBy",
        default_factory=list,
    )
    entry_type: DocketEntryType = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryType"),
    )
    attachments: list[_Document] = []

    @field_validator("entry_type", mode="before", json_schema_input_type=str)
    @classmethod
    def entry_type_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> DocketEntryType:
        """
        Validates and converts a ACIS docket entry type string to a
        DocketEntryType enum value.

        :param value: The docket entry type string from the API response.
        :param info: Pydantic validation info.

        :return: The corresponding DocketEntryType enum value.
        """
        if isinstance(info.context, DeserializableContext):
            return DocketEntryType(value)

        if not isinstance(value, str):
            raise ValueError(f"expected str, but got {type(value).__name__}.")
        s = value.lower()
        if s not in cls.DOCKET_ENTRY_TYPE_MAP:
            logger.error("Unrecognized ACIS docket entry type: %s", s)
            return DocketEntryType.UNASSIGNED
        return cls.DOCKET_ENTRY_TYPE_MAP[s]


_ACISDocketEntry = TypeVar("_ACISDocketEntry", bound=ACISDocketEntry[Any, Any])


class ACISDocketEntryListParser(
    PaginatedResultsParser[_ACISDocketEntry], ABC, Generic[_ACISDocketEntry]
):
    """
    Parser for ACIS docket entry list API results.

    :cvar endpoint: The API endpoint for fetching a case's docket entries.
    """

    endpoint: ClassVar[str] = "/courts/{court}/cms/cases/{case}/docketentries"
    SORT: ClassVar[str]
