from typing_extensions import override

from juriscraper.state.common.acis import ACISDocumentAccessParser
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.documents import ACISDocument
from juriscraper.state.florida.common import (
    FloridaDocketNumber,
)


class FloridaDocument(ACISDocument[FloridaDocketNumber]):
    """Extension of the Document data structure with Florida-specific fields and validation."""


class FloridaDocumentAccessParser(ACISDocumentAccessParser[FloridaDocument]):
    """Parser for Florida document list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[FloridaDocument]:
        return PaginatedResultsPage[FloridaDocument].model_validate_json(i)
