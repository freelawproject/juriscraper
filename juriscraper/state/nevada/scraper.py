"""Scraper for the Nevada court API."""

from __future__ import annotations

from typing import ClassVar

from juriscraper.state.common.acis import (
    ACISHearing,
    ACISHearingsParser,
    ACISScraper,
)
from juriscraper.state.nevada import NevadaCaseListParser
from juriscraper.state.nevada.cases import (
    NevadaCase,
    NevadaCaseInfoParser,
)
from juriscraper.state.nevada.courts import NevadaCourtID
from juriscraper.state.nevada.docket_entries import (
    NevadaDocketEntryListParser,
)
from juriscraper.state.nevada.documents import NevadaDocumentAccessParser
from juriscraper.state.nevada.parties import NevadaPartyListParser


class NevadaScraper(ACISScraper[NevadaCourtID, NevadaCase]):
    """Async scraper for the Nevada court API."""

    API_BASE: ClassVar[str] = "https://acis-api.nvcourts.gov"
    STATE: ClassVar[str] = "Nevada"
    CourtID: ClassVar[type[NevadaCourtID]] = NevadaCourtID
    CaseModel: ClassVar[type[NevadaCase]] = NevadaCase
    CaseListParser: ClassVar[type[NevadaCaseListParser]] = NevadaCaseListParser
    CaseInfoParser: ClassVar[type[NevadaCaseInfoParser]] = NevadaCaseInfoParser
    DocketEntryListParser: ClassVar[type[NevadaDocketEntryListParser]] = (
        NevadaDocketEntryListParser
    )
    PartyListParser: ClassVar[type[NevadaPartyListParser]] = (
        NevadaPartyListParser
    )
    CaseArgumentsParser: ClassVar[type[ACISHearingsParser[ACISHearing]]] = (
        ACISHearingsParser
    )
    DocumentAccessParser: ClassVar[type[NevadaDocumentAccessParser]] = (
        NevadaDocumentAccessParser
    )


if __name__ == "__main__":
    from juriscraper.state.common.acis import run_scraper_cli

    run_scraper_cli(NevadaScraper)
