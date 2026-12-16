from typing import override

from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.hearings import (
    ACISHearing,
    ACISHearingsParser,
)


class NevadaArgument(ACISHearing):
    """Data structure to capture the oral arguments associated with Florida dockets."""


class NevadaCaseArgumentsParser(ACISHearingsParser[NevadaArgument]):
    """Parser for Florida case "Oral Arguments" list."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaArgument]:
        return PaginatedResultsPage[NevadaArgument].model_validate_json(i)
