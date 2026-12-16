from typing import Annotated

from pydantic import (
    AliasPath,
    BeforeValidator,
    Field,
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
    CaseActor,
)
from juriscraper.state.docket import (
    DeserializableContext,
    DocketEntryType,
)
from juriscraper.state.nevada.documents import NevadaDocument

logger = make_default_logger()

# Retrieved 2026-03-06
NEVADA_DOCKET_ENTRY_TYPE_MAP: dict[str, DocketEntryType] = {}


def nevada_entry_type_validator(
    value: object, info: ValidationInfo[object | None]
) -> DocketEntryType:
    """
    Validates and converts a Nevada docket entry type string to a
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
    if s not in NEVADA_DOCKET_ENTRY_TYPE_MAP:
        logger.error("Unrecognized Nevada docket entry type: %s", s)
        return DocketEntryType.UNASSIGNED
    return NEVADA_DOCKET_ENTRY_TYPE_MAP[s]


class NevadaDocketEntry(ACISDocketEntry[NevadaDocument, CaseActor]):
    """
    Extension of the DocketEntry data structure with Nevada-specific fields.

    :ivar entry_type: The DocketEntryType derived from the entry type string.
    """

    entry_type: Annotated[
        DocketEntryType,
        BeforeValidator(
            nevada_entry_type_validator, json_schema_input_type=str
        ),
    ] = Field(
        validation_alias=AliasPath("docketEntryHeader", "docketEntryType"),
    )


class NevadaDocketEntryListParser(
    ACISDocketEntryListParser[NevadaDocketEntry]
):
    """Parser for Nevada docket entry list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaDocketEntry]:
        return PaginatedResultsPage[NevadaDocketEntry].model_validate_json(i)
