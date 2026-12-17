"""Scraper for the Florida court API.

Drives :class:`juriscraper.state.RequestManager.RequestManager` against the
public Florida case management API at ``https://acis-api.flcourts.gov`` and
yields parsed JSON responses for downstream ingestion. Design notes live in
https://github.com/freelawproject/courtlistener/issues/6831.

The scraper is organized around a few concerns:

- Pulling the list of courts at startup and caching their UUIDs in memory so
  later calls can build per-court URLs. The court list and per-court
  reference metadata are cached on the instance and hit at most once each
  per scraper lifetime.
- Paging through ``/courts/cms/cases`` to enumerate cases for a court and date
  range, recursively splitting the range whenever the API reports it has more
  than ``MAX_RESULTS`` matches (the cap is 10,000).
- For each case, pulling case metadata, hearings, parties, and docket entries,
  then pulling the document access record for every docket entry.

This module does not persist any data — case-list and per-case payloads are
yielded to the caller which is responsible for storage.
"""

from __future__ import annotations

from typing import ClassVar

from juriscraper.state.common.acis.scraper import ACISScraper
from juriscraper.state.florida import FloridaCaseListParser
from juriscraper.state.florida.arguments import FloridaCaseArgumentsParser
from juriscraper.state.florida.cases import (
    FloridaCase,
    FloridaCaseInfoParser,
)
from juriscraper.state.florida.courts import FloridaCourtID
from juriscraper.state.florida.docket_entries import (
    FloridaDocketEntryListParser,
)
from juriscraper.state.florida.documents import FloridaDocumentAccessParser
from juriscraper.state.florida.parties import FloridaPartyListParser


class FloridaScraper(ACISScraper[FloridaCourtID, FloridaCase]):
    """Async scraper for the Florida court API."""

    API_BASE: ClassVar[str] = "https://acis-api.flcourts.gov"
    CourtID: ClassVar[type[FloridaCourtID]] = FloridaCourtID
    CaseModel: ClassVar[type[FloridaCase]] = FloridaCase
    CaseListParser: ClassVar[type[FloridaCaseListParser]] = (
        FloridaCaseListParser
    )
    CaseInfoParser: ClassVar[type[FloridaCaseInfoParser]] = (
        FloridaCaseInfoParser
    )
    DocketEntryListParser: ClassVar[type[FloridaDocketEntryListParser]] = (
        FloridaDocketEntryListParser
    )
    PartyListParser: ClassVar[type[FloridaPartyListParser]] = (
        FloridaPartyListParser
    )
    CaseArgumentsParser: ClassVar[type[FloridaCaseArgumentsParser]] = (
        FloridaCaseArgumentsParser
    )
    DocumentAccessParser: ClassVar[type[FloridaDocumentAccessParser]] = (
        FloridaDocumentAccessParser
    )


if __name__ == "__main__":
    from juriscraper.state.common.acis import run_scraper_cli

    run_scraper_cli(FloridaScraper)
