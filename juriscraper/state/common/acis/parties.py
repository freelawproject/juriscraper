from abc import ABC
from typing import Annotated, Any, ClassVar, Generic, TypeVar
from uuid import UUID

from pydantic import UUID4, AfterValidator, AliasPath, Field

from juriscraper.lib.log_tools import make_default_logger
from juriscraper.state.common.acis.common import PaginatedResultsParser
from juriscraper.state.docket import (
    Party,
    Representative,
)

logger = make_default_logger()


class ACISPartyRepresentative(Representative):
    """
    Extension of the Representative data structure with ACIS-specific
    fields.

    :ivar party_uuid: The UUID of the represented party for use in API
        requests.
    :ivar name: The name of the representative.
    :ivar sort_name: The name used to sort this representative in lists.
    :ivar primary_flag: Whether this is the primary representative of this
        party.
    """

    party_uuid: UUID4 = Field(
        validation_alias=AliasPath("attorneyPartyHeader", "casePartyUUID"),
        default=UUID(int=0),
    )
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
    Party[_ACISPartyRepresentative], Generic[_ACISPartyRepresentative]
):
    """
    Extension of the Party data structure with ACIS-specific fields.

    :ivar party_uuid: The UUID of this party for use in API requests.
    :ivar party_type_raw: The party type field as it appears in the API
        response.
    :ivar party_type_id: Florida internal integer ID of the party type.
    :ivar party_subtype: The name of the party subtype.
    :ivar party_subtype_id: Florida internal integer ID of the party subtype.
    :ivar status: The status of the party.
    :ivar status_id: Florida internal integer ID of the party status.
    :ivar name: The name of the party.
    :ivar sort_name: Value used to sort this party in lists.
    :ivar pro_se_flag: Whether this party is self-represented.
    :ivar order_by: Unclear what this field represents.
    :ivar representatives: This party's legal representation.
    :ivar non_public_flag: Unclear what this field represents. Should always be
        false.
    :ivar party_number: Unclear what this field represents.
    :ivar involvement_type_id: Florida internal integer ID of this party's type
        of involvement in the case.
    """

    party_uuid: UUID4 = Field(
        validation_alias=AliasPath("partyHeader", "casePartyUUID")
    )
    party_type_raw: str = Field(
        validation_alias=AliasPath("partyHeader", "partyType")
    )
    party_type_id: int = Field(
        validation_alias=AliasPath("partyHeader", "partyTypeID")
    )
    party_subtype: str = Field(
        validation_alias=AliasPath("partyHeader", "partySubType")
    )
    party_subtype_id: int = Field(
        validation_alias=AliasPath("partyHeader", "partySubTypeID")
    )
    status: str = Field(
        validation_alias=AliasPath("partyHeader", "partyStatus"), default=""
    )
    status_id: int = Field(
        validation_alias=AliasPath("partyHeader", "partyStatusID")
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
        AfterValidator(lambda rs: [r for r in rs if r.name and r.party_uuid]),
    ] = Field(
        validation_alias="legalRepresentations",
        default_factory=list,
    )
    non_public_flag: bool = Field(validation_alias="nonPublicFlag")
    party_number: int = Field(validation_alias="partyNumber", default=0)
    involvement_type_id: int = Field(validation_alias="involvementTypeID")


_ACISParty = TypeVar("_ACISParty", bound=ACISParty[Any])


class ACISPartyListParser(
    PaginatedResultsParser[_ACISParty], ABC, Generic[_ACISParty]
):
    """
    Parser for ACIS party list API results.

    :cvar endpoint: The API endpoint for fetching a case's party list.
    """

    endpoint: ClassVar[str] = "/courts/{court}/cms/cases/{case}/parties"
