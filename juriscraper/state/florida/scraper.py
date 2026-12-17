"""Scraper for the Florida court API."""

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
    STATE: ClassVar[str] = "Florida"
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
