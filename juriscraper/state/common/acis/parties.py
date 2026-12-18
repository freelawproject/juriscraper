from abc import ABC
from collections.abc import Mapping
from typing import Annotated, Any, ClassVar, Generic, TypeVar

from pydantic import AfterValidator, AliasPath, Field, field_validator
from pydantic_core.core_schema import ValidationInfo

from juriscraper.lib.log_tools import make_default_logger
from juriscraper.state.common.acis.common import PaginatedResultsParser
from juriscraper.state.docket import (
    DeserializableContext,
    Party,
    PartyType,
    Representative,
)

logger = make_default_logger()


class ACISPartyRepresentative(Representative):
    """
    Extension of the Representative data structure with ACIS-specific
    fields and validation.

    :ivar name: The name of the representative.
    :ivar sort_name: The name used to sort this representative in lists.
    :ivar primary_flag: Whether this is the primary representative of this
        party.
    """

    name: str = Field(
        validation_alias=AliasPath(
            "attorneyPartyHeader", "partyActorInstance", "displayName"
        ),
        default="",
    )
    sort_name: str = Field(
        validation_alias=AliasPath(
            "attorneyPartyHeader", "partyActorInstance", "sortName"
        ),
        default="",
    )
    primary_flag: bool = Field(validation_alias="primaryFlag", default=False)


_ACISPartyRepresentative = TypeVar(
    "_ACISPartyRepresentative", bound=ACISPartyRepresentative
)


class ACISParty(
    Party[_ACISPartyRepresentative],
    Generic[_ACISPartyRepresentative],
):
    """
    Extension of the Party data structure with ACIS-specific fields and validation.

    :ivar party_type_raw: The party type field as it appears in the API
        response.
    :ivar party_subtype: The name of the party subtype.
    :ivar status: The status of the party.
    :ivar name: The name of the party.
    :ivar sort_name: Value used to sort this party in lists.
    :ivar pro_se_flag: Whether this party is self-represented.
    :ivar order_by: Unclear what this field represents.
    :ivar representatives: This party's legal representation.
    :ivar party_number: Unclear what this field represents.
    :ivar involvement_type_id: ACIS internal integer ID of this party's type
        of involvement in the case.
    :ivar party_type: Normalized type of this party.
    """

    PARTY_TYPE_MAP: ClassVar[Mapping[str, PartyType]]

    party_type_raw: str = Field(
        validation_alias=AliasPath("partyHeader", "partyType")
    )
    party_subtype: str = Field(
        validation_alias=AliasPath("partyHeader", "partySubType")
    )
    status: str = Field(
        validation_alias=AliasPath("partyHeader", "partyStatus"), default=""
    )
    name: str = Field(
        validation_alias=AliasPath(
            "partyHeader", "partyActorInstance", "displayName"
        ),
        default="",
    )
    sort_name: str = Field(
        validation_alias=AliasPath(
            "partyHeader", "partyActorInstance", "sortName"
        ),
        default="",
    )
    pro_se_flag: bool = Field(validation_alias="proSeFlag")
    order_by: int = Field(validation_alias="orderBy")
    representatives: Annotated[
        list[_ACISPartyRepresentative],
        AfterValidator(lambda rs: [r for r in rs if r.name]),
    ] = Field(
        validation_alias="legalRepresentations",
        default_factory=list,
    )
    party_number: int = Field(validation_alias="partyNumber", default=0)
    involvement_type_id: int = Field(validation_alias="involvementTypeID")
    party_type: PartyType = Field(
        validation_alias=AliasPath("partyHeader", "partySubType")
    )

    @field_validator("party_type", mode="before", json_schema_input_type=str)
    @classmethod
    def entry_type_validator(
        cls, value: object, info: ValidationInfo[object | None]
    ) -> PartyType:
        """Validates and converts a ACIS party type string to a PartyType
        enum value.

        :param value: The party type string from the API response.
        :param info: Pydantic validation info.

        :return: The corresponding PartyType enum value.
        """
        if isinstance(info.context, DeserializableContext):
            return PartyType(value)

        if not isinstance(value, str):
            raise ValueError(f"expected str, but got {type(value).__name__}.")
        s = value.lower()
        if s not in cls.PARTY_TYPE_MAP:
            logger.error("Unrecognized Florida party type: %s", s)
            return PartyType.UNASSIGNED
        return cls.PARTY_TYPE_MAP[s]


_ACISParty = TypeVar("_ACISParty", bound=ACISParty[Any])


class ACISPartyListParser(
    PaginatedResultsParser[_ACISParty], ABC, Generic[_ACISParty]
):
    """
    Parser for ACIS party list API results.

    :cvar endpoint: The API endpoint for fetching a case's party list.
    """

    endpoint: ClassVar[str] = "/courts/{court}/cms/cases/{case}/parties"
