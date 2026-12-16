from typing import Annotated

from pydantic import AfterValidator, AliasPath, Field
from typing_extensions import override

from juriscraper.state.common.acis import ACISDocumentAccessParser
from juriscraper.state.common.acis.common import (
    PaginatedResultsPage,
)
from juriscraper.state.common.acis.documents import ACISDocument
from juriscraper.state.florida.common import (
    florida_docket_number_validator,
)


class FloridaDocument(ACISDocument):
    """
    Extension of the Document data structure with Florida-specific fields.

    :ivar case_number: The case number this document belongs to.
    """

    case_number: Annotated[
        str, AfterValidator(florida_docket_number_validator)
    ] = Field(validation_alias=AliasPath("caseHeader", "caseNumber"))


class FloridaDocumentAccessParser(ACISDocumentAccessParser[FloridaDocument]):
    """Parser for Florida document list API results."""

    @override
    def parse_full(self, i: str) -> PaginatedResultsPage[FloridaDocument]:
        return PaginatedResultsPage[FloridaDocument].model_validate_json(i)
