from abc import ABC
from typing import Annotated, Any, ClassVar, Generic, TypeVar

from pydantic import AfterValidator, AliasPath, Field

from juriscraper.lib.log_tools import make_default_logger
from juriscraper.state.common.acis.common import PaginatedResultsParser
from juriscraper.state.docket import (
    Party,
    PartyType,
    Representative,
)

logger = make_default_logger()


class ACISPartyRepresentative(Representative):
    """
    Extension of the Representative data structure with ACIS-specific
    fields.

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
_ACISPartyType = TypeVar("_ACISPartyType", bound=PartyType)


class ACISParty(
    Party[_ACISPartyRepresentative],
    Generic[_ACISPartyRepresentative, _ACISPartyType],
):
    """
    Extension of the Party data structure with ACIS-specific fields.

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
    :ivar involvement_type_id: Florida internal integer ID of this party's type
        of involvement in the case.
    """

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
    party_type: _ACISPartyType = Field(
        validation_alias=AliasPath("partyHeader", "partySubType")
    )


_ACISParty = TypeVar("_ACISParty", bound=ACISParty[Any, Any])


class ACISPartyListParser(
    PaginatedResultsParser[_ACISParty], ABC, Generic[_ACISParty]
):
    """
    Parser for ACIS party list API results.

    :cvar endpoint: The API endpoint for fetching a case's party list.
    """

    endpoint: ClassVar[str] = "/courts/{court}/cms/cases/{case}/parties"
