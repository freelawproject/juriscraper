from typing_extensions import override

from juriscraper.state.common.acis import ACISDocumentAccessParser
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.documents import ACISDocument
from juriscraper.state.nevada.common import (
    NevadaDocketNumber,
)


class NevadaDocument(ACISDocument[NevadaDocketNumber]):
    """Extension of the Document data structure with Nevada-specific fields and validation."""


class NevadaDocumentAccessParser(ACISDocumentAccessParser[NevadaDocument]):
    """Parser for Nevada document list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaDocument]:
        return PaginatedResultsPage[NevadaDocument].model_validate_json(i)
