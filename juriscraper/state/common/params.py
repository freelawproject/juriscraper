"""Shared entry-parameter models for ``juriscraper/sd/state`` scrapers."""

from __future__ import annotations

import re
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, timedelta
from typing import Any

from dateutil.relativedelta import relativedelta
from jkent.common.param_models import DateRange, PersistedSpeculativeRange
from pydantic import GetJsonSchemaHandler, model_validator
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema
from typing_extensions import override

#: One offset (``[+-]<n><unit>``), optionally followed by a second,
#: comma-separated one. Surrounding and inter-token whitespace is tolerated.
_SHORTHAND_RE = re.compile(r"\s*[+-]\d+[dwmy]\s*(?:,\s*[+-]\d+[dwmy]\s*)?")
_OFFSET_RE = re.compile(r"([+-])(\d+)([dwmy])")

#: Anchor the relative offsets of an :class:`InferrableDateRange` shorthand
#: resolve against. When unset (the default), shorthands resolve against
#: :meth:`datetime.date.today`. Set it — usually via the :func:`anchor_date`
#: context manager — to pin resolution to a fixed date (e.g. a run's logical
#: "as of" date, or a frozen clock in tests).
ANCHOR_DATE: ContextVar[date | None] = ContextVar("anchor_date", default=None)


@contextmanager
def anchor_date(value: date) -> Generator[None, None, None]:
    """Resolve :class:`InferrableDateRange` shorthands against ``value``.

    Sets :data:`ANCHOR_DATE` for the duration of the ``with`` block and
    restores the previous value on exit::

        with anchor_date(date(2026, 7, 1)):
            dr = InferrableDateRange.model_validate("-4d")
            # dr == DateRange(start=date(2026, 6, 27), end=date(2026, 7, 1))
    """
    token = ANCHOR_DATE.set(value)
    try:
        yield
    finally:
        ANCHOR_DATE.reset(token)


def _resolve_anchor() -> date:
    """Return the current anchor date, defaulting to today."""
    anchor = ANCHOR_DATE.get()
    return anchor if anchor is not None else date.today()


def _apply_offset(token: str, anchor: date) -> date:
    """Apply a single ``[+-]<n><unit>`` offset to ``anchor``.

    ``token`` is assumed to already match :data:`_OFFSET_RE` (the whole
    shorthand having been checked against :data:`_SHORTHAND_RE`). Days and
    weeks use exact arithmetic; months and years use calendar-aware
    :class:`dateutil.relativedelta`.

    Raises ``ValueError`` if the result is not a representable date. The
    arithmetic can raise ``OverflowError``, which pydantic would not turn
    into a ``ValidationError``.
    """
    match = _OFFSET_RE.fullmatch(token.strip())
    assert match is not None  # guaranteed by the _SHORTHAND_RE check
    sign, magnitude, unit = match.groups()
    amount = int(magnitude) * (-1 if sign == "-" else 1)
    try:
        if unit == "d":
            return anchor + timedelta(days=amount)
        if unit == "w":
            return anchor + timedelta(weeks=amount)
        if unit == "m":
            return anchor + relativedelta(months=amount)
        return anchor + relativedelta(years=amount)
    except OverflowError as e:
        raise ValueError(f"date-range offset {token!r} is out of range") from e


class InferrableDateRange(DateRange):
    """A :class:`~jkent.common.param_models.DateRange` that also accepts a
    relative-offset shorthand string.

    A full ``{"start": ..., "end": ...}`` object validates exactly like the
    parent ``DateRange``. Additionally, a **string** of the form::

        [+-]<n><unit>[,[+-]<n><unit>]

    where ``<unit>`` is one of ``d`` (days), ``w`` (weeks), ``m`` (months) or
    ``y`` (years), is expanded relative to an *anchor date* into a concrete
    ``{start, end}`` pair. The anchor is taken from the :data:`ANCHOR_DATE`
    context var (see :func:`anchor_date`) and defaults to today.

    One offset or two may be given. A single offset pairs with the anchor
    itself (i.e. an implicit ``+0d``). The two resulting dates are ordered so
    :attr:`start` is always the earlier one, regardless of the order written.

    With an anchor of ``2026-07-01``::

        "-4d"      -> start=2026-06-27, end=2026-07-01
        "-3d,+1d"  -> start=2026-06-28, end=2026-07-02
        "-1d,-4d"  -> start=2026-06-27, end=2026-06-30

    Months and years use calendar arithmetic (:class:`dateutil.relativedelta`),
    so ``-1m`` from ``2026-03-31`` is ``2026-02-28``.
    """

    @model_validator(mode="before")
    @classmethod
    def _expand_shorthand(cls, data: Any) -> Any:
        """Expand a shorthand string into a ``{start, end}`` mapping.

        Non-string input (a mapping, an existing model) is passed through
        untouched for normal ``DateRange`` field validation.
        """
        if not isinstance(data, str):
            return data
        if _SHORTHAND_RE.fullmatch(data) is None:
            raise ValueError(
                f"invalid date-range shorthand {data!r}; expected one or two "
                "comma-separated offsets like '-4d' or '-3d,+1d' "
                "(units: d, w, m, y)"
            )
        anchor = _resolve_anchor()
        tokens = data.split(",")
        if len(tokens) == 1:
            tokens.append("+0d")
        start, end = sorted(_apply_offset(t, anchor) for t in tokens)
        return {"start": start, "end": end}

    @classmethod
    @override
    def __get_pydantic_json_schema__(
        cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        """Describe both accepted inputs: the object or a shorthand string."""
        return {
            "anyOf": [
                handler(core_schema),
                {
                    "type": "string",
                    "pattern": f"^(?:{_SHORTHAND_RE.pattern})$",
                },
            ]
        }


class CourtRange(PersistedSpeculativeRange):
    """A ``SpeculativeRange`` tagged with the CourtListener court id it probes.

    The driver dispatches a speculative entry with **only** its speculative
    param — it calls ``entry(<speculative_param>=range)`` and binds no other
    arguments — so a scraper that speculates across several courts can't take
    ``court_ids`` as a separate argument. The target court rides here instead:
    seed one ``CourtRange`` per court. The driver's ``from_int`` advancement
    preserves ``court_id`` (and any subclass fields) because it copies via
    ``model_copy``.

    Sites whose search key *is* the CourtListener id use ``CourtRange``
    directly and read :attr:`court_id`. Sites that address courts by a
    site-specific key (a letter prefix, a numeric id, …) subclass and override
    :meth:`search_key` to translate, typically via a ``court_id``-keyed dict.
    """

    court_id: str
    """CourtListener court id this range probes (e.g. ``"cal"``)."""

    def search_key(self) -> str:
        """Return the site's search key for this court.

        Base implementation returns the court id unchanged; override to
        translate a CourtListener id into the value the site searches by.
        """
        return self.court_id


class YearlySpeculativeRange(PersistedSpeculativeRange):
    """A ``SpeculativeRange`` with a ``year`` field for year-partitioned IDs.

    For scrapers that partition IDs by year (e.g. docket numbers of the form
    ``2025-00123``): supply one template per year via ``seed_params``.
    Subclasses jkent's :class:`~jkent.common.param_models.PersistedSpeculativeRange`,
    so it also accepts a ``[key]`` cursor reference. ``seed_range``/
    ``from_int``/``max_gap`` are inherited unchanged; ``from_int`` copies via
    ``model_copy``, so ``year`` is carried through advancement.
    """

    year: int
    """The calendar year for this partition."""
