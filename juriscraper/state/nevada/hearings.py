from typing_extensions import override

from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.hearings import (
    ACISHearing,
    ACISHearingsParser,
)


class NevadaHearing(ACISHearing):
    """Data structure to capture the oral arguments associated with Nevada dockets.

    Nevada does not appear to use the hearings endpoint so this is a stub for the scraper."""


class NevadaHearingsParser(ACISHearingsParser[NevadaHearing]):
    """Parser for Nevada case "Oral Arguments" list."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaHearing]:
        return PaginatedResultsPage[NevadaHearing].model_validate_json(i)
