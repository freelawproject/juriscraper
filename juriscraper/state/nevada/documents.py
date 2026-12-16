from typing import Annotated

from pydantic import AfterValidator, AliasPath, Field
from typing_extensions import override

from juriscraper.state.common.acis import ACISDocumentAccessParser
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.documents import ACISDocument
from juriscraper.state.nevada.common import (
    nevada_docket_number_validator,
)


class NevadaDocument(ACISDocument):
    """
    Extension of the Document data structure with Nevada-specific fields.

    :ivar case_number: The case number this document belongs to.
    """

    case_number: Annotated[
        str, AfterValidator(nevada_docket_number_validator)
    ] = Field(validation_alias=AliasPath("caseHeader", "caseNumber"))


class NevadaDocumentAccessParser(ACISDocumentAccessParser[NevadaDocument]):
    """Parser for Nevada document list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[NevadaDocument]:
        return PaginatedResultsPage[NevadaDocument].model_validate_json(i)
