from collections.abc import Mapping
from typing import ClassVar

from pydantic import AliasPath, BaseModel, Field
from typing_extensions import override

from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.docket_entries import (
    ACISDocketEntry,
    ACISDocketEntryListParser,
)
from juriscraper.state.docket import DocketEntryType
from juriscraper.state.nevada.documents import NevadaDocument


class CaseActor(BaseModel):
    """
    A party or actor associated with a docket entry submission.

    :ivar party_name: The name of the party.
    :ivar attorney_name: The name of the party's attorney if applicable.
    """

    party_name: str = Field(
        validation_alias=AliasPath("party", "partyActorInstance", "sortName"),
    )
    attorney_name: str | None = Field(
        validation_alias=AliasPath(
            "attorney", "partyActorInstance", "sortName"
        ),
        default=None,
    )


class NevadaDocketEntry(ACISDocketEntry[NevadaDocument, CaseActor]):
    """Extension of the DocketEntry data structure with Nevada-specific fields and validation."""

    # Retrieved 2026-12-17
    DOCKET_ENTRY_TYPE_MAP: ClassVar[Mapping[str, DocketEntryType]] = {
        "administrative case": DocketEntryType.PROCEDURAL,
        "appendix": DocketEntryType.APPENDIX,
        "bar admission": DocketEntryType.UNKNOWN,
        "brief": DocketEntryType.BRIEF,
        "case status update": DocketEntryType.PROCEDURAL,
        "docketing statement": DocketEntryType.PROCEDURAL,
        "exhibit": DocketEntryType.EXHIBIT,
        "fast track brief": DocketEntryType.BRIEF,
        "filing fee": DocketEntryType.PROCEDURAL,
        "letter/incoming": DocketEntryType.LETTER,
        "motion": DocketEntryType.MOTION,
        "notice of appeal documents": DocketEntryType.NOTICE,
        "notice/incoming": DocketEntryType.NOTICE,
        "notice/outgoing": DocketEntryType.NOTICE,
        "opinion/dispositional": DocketEntryType.DISPOSITION,
        "opinion/non-dispositional": DocketEntryType.UNKNOWN,
        "order/clerk's": DocketEntryType.ORDER,
        "order/dispositional": DocketEntryType.ORDER,
        "order/dispositional bar": DocketEntryType.ORDER,
        "order/incoming": DocketEntryType.ORDER,
        "order/procedural": DocketEntryType.ORDER,
        "other": DocketEntryType.UNKNOWN,
        "other administrative": DocketEntryType.UNKNOWN,
        "other incoming document": DocketEntryType.UNKNOWN,
        "petition/bar": DocketEntryType.PETITION,
        "petition/writ": DocketEntryType.PETITION,
        "post-judgment order": DocketEntryType.ORDER,
        "post-judgment order/dispositional": DocketEntryType.ORDER,
        "post-judgment petition": DocketEntryType.PETITION,
        "record on appeal documents": DocketEntryType.PROCEDURAL,
        "remittitur": DocketEntryType.PROCEDURAL,
        "settlement notice": DocketEntryType.NOTICE,
        "settlement order/dispositional": DocketEntryType.DISPOSITION,
        "settlement order/procedural": DocketEntryType.ORDER,
        "settlement program motion/stipulation": DocketEntryType.PROCEDURAL,
        "settlement program report": DocketEntryType.PROCEDURAL,
        "transcript": DocketEntryType.PROCEDURAL,
        "transcript request": DocketEntryType.PROCEDURAL,
        "writ": DocketEntryType.ORDER,
    }

    other_submitter: str | None = Field(
        validation_alias="otherSubmitter", default=None
    )


class NevadaDocketEntryListParser(
    ACISDocketEntryListParser[NevadaDocketEntry]
):
    """Parser for Nevada docket entry list API results."""

    SORT: ClassVar[str] = "docketEntryHeader.filedDate,desc"

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaDocketEntry]:
        return PaginatedResultsPage[NevadaDocketEntry].model_validate_json(i)
