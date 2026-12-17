from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import ClassVar, Generic, TypeVar, final

from pydantic import AliasPath, BaseModel, Field
from typing_extensions import override

from juriscraper.abstract_parser import LegacyParser

ResultType = TypeVar("ResultType")


def datetime_str_to_date_validator(i: str) -> date:
    """
    Pydantic validator to extract the date component of a datetime string,
    discarding the time because Pydantic refuses to do that.

    :param i: The datetime string.
    :return: The date component.
    """
    return datetime.fromisoformat(i).date()


class BasePaginatedResultsPage(BaseModel):
    """
    Metadata about ACIS paginated API results.

    :ivar page_size: The number of results per page. This should be greater
        than or equal to the length of the results list in
        PaginatedResults.
    :ivar total_elements: The total number of elements in the results list.
    :ivar total_pages: The total number of pages in the results list.
    :ivar page_number: The page number of the current results list.
    """

    page_size: int = Field(validation_alias="size")
    total_elements: int = Field(validation_alias="totalElements")
    total_pages: int = Field(validation_alias="totalPages")
    page_number: int = Field(validation_alias="number")


class PaginatedResultsPage(BaseModel, Generic[ResultType]):
    """
    Helper model for parsing ACIS paginated API results.

    :ivar results: One page of entries matching the API query.
    :ivar page: Information about the total number of results and the pagination state.
    """

    results: list[ResultType] = Field(
        validation_alias=AliasPath("_embedded", "results"),
        default_factory=list,
    )
    page: BasePaginatedResultsPage


class PaginatedResultsParser(
    LegacyParser[list[ResultType]], ABC, Generic[ResultType]
):
    endpoint: ClassVar[str] = ""

    # Unfortunately, since generics in Python are weird, we have to reimplement
    # this for each deriving class instead of just doing it once with the
    # generic type.
    @abstractmethod
    def parse_full(self, i: str) -> PaginatedResultsPage[ResultType]: ...

    @override
    @final
    def _parse(self, i: str) -> list[ResultType]:
        return self.parse_full(i).results
