from collections.abc import Awaitable
from datetime import date
from typing import Literal, NotRequired, TypedDict, final

from typing_extensions import override

from juriscraper.lib.string_utils import convert_date_string
from juriscraper.OralArgumentSite import OralArgumentSite


class Case(TypedDict):
    url: str
    docket: str
    name: str
    date: str
    judge: NotRequired[str]
    attorney: NotRequired[str]

    created_date: NotRequired[str]  # TODO: only for the benefit of ca9 sorting


class OralArgumentSiteLinear(OralArgumentSite):
    """This class can be used for any site that needs to be scraped linearly,
    instead of, for example, with separate html path parsing getters. Sometimes
    it is just easier and less repetitive to scrape a site this way, in which
    case you can simply extend this class and implement _process_html().
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases: list[Case] = []
        self.status = None

    @override
    def _process_html(self) -> None | Awaitable[None]:
        raise Exception(
            "Must implement _process_html() on OralArgumentSiteLinear child"
        )

    @final
    @override
    def _get_case_names(self) -> list[str]:
        return [case["name"] for case in self.cases]

    @final
    @override
    def _get_download_urls(self) -> list[str]:
        return [case["url"] for case in self.cases]

    @final
    @override
    def _get_case_dates(self) -> list[date | None]:
        return [convert_date_string(case["date"]) for case in self.cases]

    @final
    @override
    def _get_docket_numbers(self) -> list[str] | None:
        return [case["docket"] for case in self.cases]

    # optional getters below

    @final
    def _get_optional_field_by_id(
        self, id: Literal["judge"] | Literal["attorney"]
    ) -> list[str] | None:
        if not self.cases:
            return None

        # The repetition below is done for the benefit of the type checker.
        match id:
            case "judge":
                values = [case[id] for case in self.cases if "judge" in case]
            case "attorney":
                values = [
                    case[id] for case in self.cases if "attorney" in case
                ]

        # If field omitted from any case, omit from all (return `None`)
        # TODO: optional-ize type so that any present values are conserved.
        if len(values) != len(self.cases):
            return None

        return values

    @final
    @override
    def _get_judges(self) -> list[str] | None:
        return self._get_optional_field_by_id("judge")

    @final
    @override
    def _get_attorneys(self) -> list[str] | None:
        return self._get_optional_field_by_id("attorney")
