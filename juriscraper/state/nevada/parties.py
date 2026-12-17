from typing import Annotated

from pydantic import AliasPath, BeforeValidator, Field
from pydantic_core.core_schema import ValidationInfo
from typing_extensions import override

from juriscraper.lib.log_tools import make_default_logger
from juriscraper.state.common.acis import ACISParty
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.parties import (
    ACISPartyListParser,
    ACISPartyRepresentative,
)
from juriscraper.state.docket import (
    DeserializableContext,
    PartyType,
)

logger = make_default_logger()

# Retrieved 2026-12-17
NEVADA_PARTY_TYPE_MAP: dict[str, PartyType] = {
    "amicus curiae": PartyType.AMICUS,
    "appellant": PartyType.APPELLANT,
    "appellant/cross-respondent": PartyType.APPELLANT,
    "associated attorney": PartyType.UNKNOWN,
    "attorney": PartyType.UNKNOWN,
    "chair": PartyType.COURT,
    "committee member": PartyType.COURT,
    "court recorder": PartyType.COURT,
    "court reporter": PartyType.COURT,
    "cross-respondent": PartyType.RESPONDENT,
    "district court clerk": PartyType.COURT,
    "district judge": PartyType.COURT,
    "migrated attorney": PartyType.UNKNOWN,
    "notice only": PartyType.UNKNOWN,
    "other": PartyType.UNKNOWN,
    "petitioner": PartyType.PETITIONER,
    "real party in interest": PartyType.RPI,
    "reference party": PartyType.UNKNOWN,
    "respondent": PartyType.RESPONDENT,
    "respondent/cross-appellant": PartyType.RESPONDENT,
    "settlement judge": PartyType.COURT,
    "state bar staff": PartyType.BAR,
    "transcriber": PartyType.COURT,
    "united states supreme court": PartyType.UNKNOWN,
}


def nevada_party_type_validator(
    value: object, info: ValidationInfo[object | None]
) -> PartyType:
    """Validates and converts a Nevada party type string to a PartyType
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
    if s not in NEVADA_PARTY_TYPE_MAP:
        logger.error("Unrecognized Nevada party type: %s", s)
        return PartyType.UNASSIGNED
    return NEVADA_PARTY_TYPE_MAP[s]


class NevadaPartyRepresentative(ACISPartyRepresentative):
    """Extension of the Representative data structure with Nevada-specific
    fields."""


class NevadaParty(ACISParty[NevadaPartyRepresentative]):
    """
    Extension of the Party data structure with Nevada-specific fields.

    :ivar party_type: Conversion of the party subtype field to the PartyType
        enum.
    """

    party_type: Annotated[
        PartyType,
        BeforeValidator(
            nevada_party_type_validator, json_schema_input_type=str
        ),
    ] = Field(validation_alias=AliasPath("partyHeader", "partySubType"))


class NevadaPartyListParser(ACISPartyListParser[NevadaParty]):
    """Parser for Nevada party list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaParty]:
        return PaginatedResultsPage[NevadaParty].model_validate_json(i)
