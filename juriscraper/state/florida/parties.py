from collections.abc import Mapping
from typing import ClassVar
from uuid import UUID

from pydantic import UUID4, AliasPath, Field
from typing_extensions import override

from juriscraper.state.common.acis import ACISParty
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.parties import (
    ACISPartyListParser,
    ACISPartyRepresentative,
)
from juriscraper.state.docket import PartyType


class FloridaPartyRepresentative(ACISPartyRepresentative):
    """Extension of the Representative data structure with Florida-specific fields and validation.

    :ivar party_uuid: The UUID of the represented party for use in API
        requests.
    """

    party_uuid: UUID4 = Field(
        validation_alias=AliasPath("attorneyPartyHeader", "casePartyUUID"),
        default=UUID(int=0),
    )


class FloridaParty(ACISParty[FloridaPartyRepresentative]):
    """Extension of the Party data structure with Florida-specific fields and validation.

    :ivar party_uuid: The UUID of this party for use in API requests.
    :ivar party_type: Conversion of the party subtype field to the PartyType
        enum.
    :ivar party_type_id: Florida internal integer ID of the party type.
    :ivar party_subtype_id: Florida internal integer ID of the party subtype.
    :ivar status_id: Florida internal integer ID of the party status.
    :ivar non_public_flag: Unclear what this field represents. Should always be
        false.
    """

    PARTY_TYPE_MAP: ClassVar[Mapping[str, PartyType]] = {
        "appellant": PartyType.APPELLANT,
        "appellant/cross-appellee": PartyType.APPELLANT,
        "petitioner": PartyType.PETITIONER,
        "petitioner/cross-respondent": PartyType.PETITIONER,
        "appellee": PartyType.APPELLEE,
        "appellee/cross-appellant": PartyType.APPELLEE,
        "respondent": PartyType.RESPONDENT,
        "respondent/cross-petitioner": PartyType.RESPONDENT,
        "cross-appellant": PartyType.APPELLANT,
        "cross-appellee": PartyType.APPELLEE,
        "cross-petitioner": PartyType.PETITIONER,
        "cross-respondent": PartyType.RESPONDENT,
        "intervenor": PartyType.UNKNOWN,
        "receiver": PartyType.UNKNOWN,
        "complainant": PartyType.UNKNOWN,
        "amicus - appellant": PartyType.APPELLANT,
        "amicus - appellee": PartyType.APPELLEE,
        "amicus - no position": PartyType.UNKNOWN,
        "amicus - petitioner": PartyType.PETITIONER,
        "amicus - respondent": PartyType.RESPONDENT,
        "amicus curiae": PartyType.UNKNOWN,
        "bar liaison": PartyType.UNKNOWN,
        "chair-committee": PartyType.UNKNOWN,
        "chair-hearing panel": PartyType.UNKNOWN,
        "commenter": PartyType.UNKNOWN,
        "judge of compensation claims": PartyType.UNKNOWN,
        "judge/judicial officer": PartyType.UNKNOWN,
        "lower tribunal clerk": PartyType.UNKNOWN,
        "opponent": PartyType.UNKNOWN,
        "past chair-committee": PartyType.UNKNOWN,
        "past chair-hearing panel": PartyType.UNKNOWN,
        "past vice chair-committee": PartyType.UNKNOWN,
        "proponent": PartyType.UNKNOWN,
        "sponsor": PartyType.UNKNOWN,
        "vice chair-committee": PartyType.UNKNOWN,
    }

    party_uuid: UUID4 = Field(
        validation_alias=AliasPath("partyHeader", "casePartyUUID")
    )
    party_type_id: int = Field(
        validation_alias=AliasPath("partyHeader", "partyTypeID")
    )
    party_subtype_id: int = Field(
        validation_alias=AliasPath("partyHeader", "partySubTypeID")
    )
    status_id: int = Field(
        validation_alias=AliasPath("partyHeader", "partyStatusID")
    )
    non_public_flag: bool = Field(validation_alias="nonPublicFlag")


class FloridaPartyListParser(ACISPartyListParser[FloridaParty]):
    """Parser for Florida party list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[FloridaParty]:
        return PaginatedResultsPage[FloridaParty].model_validate_json(i)
