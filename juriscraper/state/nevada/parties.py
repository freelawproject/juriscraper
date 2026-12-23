from collections.abc import Mapping
from typing import ClassVar

from pydantic import Field
from pydantic.aliases import AliasPath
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


class NevadaPartyRepresentative(ACISPartyRepresentative):
    """Extension of the Representative data structure with Nevada-specific fields and validation."""

    organization: str | None = Field(
        validation_alias=AliasPath(
            "legalOrganizationPartyHeader",
            "partyActorInstance",
            "displayName",
        ),
        default=None,
    )


class NevadaParty(ACISParty[NevadaPartyRepresentative]):
    """Extension of the Party data structure with Nevada-specific fields and validation."""

    # Retrieved 2026-12-17
    PARTY_TYPE_MAP: ClassVar[Mapping[str, PartyType]] = {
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


class NevadaPartyListParser(ACISPartyListParser[NevadaParty]):
    """Parser for Nevada party list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaParty]:
        return PaginatedResultsPage[NevadaParty].model_validate_json(i)
