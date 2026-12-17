from typing_extensions import override

from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.hearings import (
    ACISHearing,
    ACISHearingsParser,
)


class FloridaArgument(ACISHearing):
    """Data structure to capture the oral arguments associated with Florida dockets."""


class FloridaCaseArgumentsParser(ACISHearingsParser[FloridaArgument]):
    """Parser for Florida case "Oral Arguments" list."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[FloridaArgument]:
        return PaginatedResultsPage[FloridaArgument].model_validate_json(i)
