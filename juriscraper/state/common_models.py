from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Self

from pydantic import AfterValidator

from juriscraper.lib.html_utils import clean_html
from juriscraper.lib.string_utils import harmonize

# These run after ``str`` validation so that a missing value is reported as a
# ValidationError: ``clean_html(None)`` raises a TypeError, and
# ``harmonize(None)`` returns the string "None".
CleanHTMLString = Annotated[str, AfterValidator(clean_html)]
HarmonizedCaseName = Annotated[str, AfterValidator(harmonize)]


class CourtVocabulary(StrEnum):
    """Base for the vocabularies court sites publish.

    A member is the string the site prints, so it compares and serializes as
    that string, and carries two more things: ``code``, a small integer that is
    part of the published vocabulary and never changes or gets reused, and
    ``label``, its display form.

    Codes 0 and 999 are reserved and never belong to a member, so that a
    consumer storing codes has a value for "the court stated nothing" and one
    for "the court stated something this vocabulary does not cover" -- the two
    cases these enums express as ``None``.
    """

    code: int
    label: str

    def __new__(cls, value: str, code: int, label: str) -> Self:
        member = str.__new__(cls, value)
        member._value_ = value
        member.code = code
        member.label = label
        return member

    @classmethod
    def parse(cls, value: str | None) -> Self | None:
        """Return the member for ``value``, or None when nothing covers it.

        Ignores case and surrounding whitespace.
        """
        folded = (value or "").strip().casefold()
        return next((m for m in cls if m.value.casefold() == folded), None)
