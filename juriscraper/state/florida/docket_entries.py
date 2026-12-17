from typing import Annotated

from pydantic import (
    AliasPath,
    BeforeValidator,
    Field, BaseModel,
)
from pydantic_core.core_schema import ValidationInfo
from typing_extensions import override

from juriscraper.lib.log_tools import make_default_logger
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.docket_entries import (
    ACISDocketEntry,
    ACISDocketEntryListParser,
)
from juriscraper.state.docket import (
    DeserializableContext,
    DocketEntryType,
)
from juriscraper.state.florida.documents import FloridaDocument

logger = make_default_logger()

# Retrieved 2026-03-06
FLORIDA_DOCKET_ENTRY_TYPE_MAP: dict[str, DocketEntryType] = {
    "bar discipline (before a referee) (sc)": DocketEntryType.UNKNOWN,
    "brief": DocketEntryType.BRIEF,
    "disposition (sc)": DocketEntryType.DISPOSITION,
    "disposition by opinion": DocketEntryType.DISPOSITION,
    "disposition by order": DocketEntryType.DISPOSITION,
    "disposition by pca": DocketEntryType.DISPOSITION,
    "disposition by pcd": DocketEntryType.DISPOSITION,
    "event": DocketEntryType.EVENT,
    "fsc to ussc roa (sc)": DocketEntryType.UNKNOWN,
    "letter": DocketEntryType.LETTER,
    "letter-case (sc)": DocketEntryType.LETTER,
    "mandate": DocketEntryType.UNKNOWN,
    "mediation": DocketEntryType.UNKNOWN,
    "misc. events": DocketEntryType.EVENT,
    "miscellaneous document": DocketEntryType.UNKNOWN,
    "motion (sc)": DocketEntryType.MOTION,
    "motions extensions": DocketEntryType.MOTION,
    "motions other": DocketEntryType.MOTION,
    "motions relating to attorney fees/costs": DocketEntryType.MOTION,
    "motions relating to briefs": DocketEntryType.MOTION,
    "motions relating to oral argument": DocketEntryType.MOTION,
    "motions relating to parties and counsel": DocketEntryType.MOTION,
    "motions relating to records": DocketEntryType.MOTION,
    "notice": DocketEntryType.NOTICE,
    "opinion": DocketEntryType.UNKNOWN,
    "order": DocketEntryType.ORDER,
    "petition": DocketEntryType.PETITION,
    "post-disposition motions": DocketEntryType.MOTION,
    "post-disposition responses": DocketEntryType.UNKNOWN,
    "recognizing agreed extension": DocketEntryType.UNKNOWN,
    "record": DocketEntryType.UNKNOWN,
    "record sent to supreme court": DocketEntryType.UNKNOWN,
    "response": DocketEntryType.UNKNOWN,
    "supreme court": DocketEntryType.UNKNOWN,
    "tpr/dependency": DocketEntryType.UNKNOWN,
}


def florida_entry_type_validator(
    value: object, info: ValidationInfo[object | None]
) -> DocketEntryType:
    """
    Validates and converts a Florida docket entry type string to a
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
    if s not in FLORIDA_DOCKET_ENTRY_TYPE_MAP:
        logger.error("Unrecognized Florida docket entry type: %s", s)
        return DocketEntryType.UNASSIGNED
    return FLORIDA_DOCKET_ENTRY_TYPE_MAP[s]

class CaseActor(BaseModel):
    """
    A party or actor associated with a docket entry submission.

    :ivar display_name: The display name of the actor.
    :ivar sort_name: The name used to sort this actor in lists.
    """

    display_name: str = Field(
        validation_alias=AliasPath("partyActorInstance", "displayName")
    )
    sort_name: str = Field(
        validation_alias=AliasPath("partyActorInstance", "sortName")
    )

class FloridaDocketEntry(ACISDocketEntry[FloridaDocument, CaseActor]):
    """
    Extension of the DocketEntry data structure with Florida-specific fields.

    :ivar entry_type: The DocketEntryType derived from the entry type string.
    """

    entry_type: Annotated[
        DocketEntryType,
        BeforeValidator(
            florida_entry_type_validator, json_schema_input_type=str
        ),
    ] = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryType"),
    )


class FloridaDocketEntryListParser(
    ACISDocketEntryListParser[FloridaDocketEntry]
):
    """Parser for Florida docket entry list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[FloridaDocketEntry]:
        return PaginatedResultsPage[FloridaDocketEntry].model_validate_json(i)
