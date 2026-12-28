from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated

from jkent.common.data_models import ScrapedData
from pydantic import BeforeValidator
from typing_extensions import override

from juriscraper.state.common_models import CleanHTMLString, HarmonizedCaseName

from .vocabularies import CodedPublicationStatus


class CaCourtID(StrEnum):
    """Standardized IDs for the California appellate courts."""

    SUPREME_COURT = "cal"
    """California Supreme Court"""
    FIRST_COA = "calctapp1d"
    """California Court of Appeal, First Appellate District"""
    SECOND_COA = "calctapp2d"
    """California Court of Appeal, Second Appellate District"""
    THIRD_COA = "calctapp3d"
    """California Court of Appeal, Third Appellate District"""
    FOURTH_COA_DIV_1 = "calctapp4d1"
    """California Court of Appeal, Fourth Appellate District, Division 1"""
    FOURTH_COA_DIV_2 = "calctapp4d2"
    """California Court of Appeal, Fourth Appellate District, Division 2"""
    FOURTH_COA_DIV_3 = "calctapp4d3"
    """California Court of Appeal, Fourth Appellate District, Division 3"""
    FIFTH_COA = "calctapp5d"
    """California Court of Appeal, Fifth Appellate District"""
    SIXTH_COA = "calctapp6d"
    """California Court of Appeal, Sixth Appellate District"""


# Every accepted court id -> the CourtListener id we emit. Covers the retired
# underscored juriscraper ids, and maps each current id to itself.
CL_COURT_IDS: dict[str, CaCourtID] = {
    CaCourtID.SUPREME_COURT: CaCourtID.SUPREME_COURT,
    "calctapp_1st": CaCourtID.FIRST_COA,
    CaCourtID.FIRST_COA: CaCourtID.FIRST_COA,
    "calctapp_2nd": CaCourtID.SECOND_COA,
    CaCourtID.SECOND_COA: CaCourtID.SECOND_COA,
    "calctapp_3rd": CaCourtID.THIRD_COA,
    CaCourtID.THIRD_COA: CaCourtID.THIRD_COA,
    "calctapp_4th_div1": CaCourtID.FOURTH_COA_DIV_1,
    CaCourtID.FOURTH_COA_DIV_1: CaCourtID.FOURTH_COA_DIV_1,
    "calctapp_4th_div2": CaCourtID.FOURTH_COA_DIV_2,
    CaCourtID.FOURTH_COA_DIV_2: CaCourtID.FOURTH_COA_DIV_2,
    "calctapp_4th_div3": CaCourtID.FOURTH_COA_DIV_3,
    CaCourtID.FOURTH_COA_DIV_3: CaCourtID.FOURTH_COA_DIV_3,
    "calctapp_5th": CaCourtID.FIFTH_COA,
    CaCourtID.FIFTH_COA: CaCourtID.FIFTH_COA,
    "calctapp_6th": CaCourtID.SIXTH_COA,
    CaCourtID.SIXTH_COA: CaCourtID.SIXTH_COA,
}


def _normalize_court_id(value: object) -> object:
    """Map a retired juriscraper court id to its CourtListener id.

    Anything ``CL_COURT_IDS`` does not cover passes through unchanged.
    """
    if isinstance(value, str):
        return CL_COURT_IDS.get(value, value)
    return value


CaCourtIdString = Annotated[str, BeforeValidator(_normalize_court_id)]
"""A string expected to hold a California court id. Not validated as one.

A key of ``CL_COURT_IDS`` is replaced by the ``CaCourtID`` it maps to. Any
other string is accepted unchanged, so a value of this type is not guaranteed
to be a known court id.
"""


class CaAppCaseUnavailable(ScrapedData):
    """A case number for which the site reports 'Case Not Found'.

    This may indicate the case doesn't exist, the number was never assigned,
    or the case is confidential.
    """

    docket_number: str
    """The case number that was searched (e.g., 'H000001')."""

    court: CaCourtIdString
    """Court id string (e.g., 'calctapp6d'); see ``CaCourtIdString``."""


class CaAppDocketEntry(ScrapedData):
    """A single entry from the Docket (Register of Actions) tab."""

    date_filed: date | None = None
    """Date of the docket entry (mm/dd/yyyy on site)."""

    description: CleanHTMLString
    """Description of the action (e.g., 'Petition for review filed')."""

    notes: CleanHTMLString | None = None
    """Additional notes, may contain party/attorney names."""


class CaAppScheduledAction(ScrapedData):
    """One outstanding deadline from the CoA "Future Scheduled Actions" tab.

    Despite the tab's name this is a list of deadlines, not a calendar of
    sittings: "Appellant's opening brief." with a ``date_due`` of 2026-06-17
    means the brief is *owed* by then.
    """

    description: CleanHTMLString
    """What is due (e.g., "Appellant's opening brief.")."""

    date_due: date | None = None
    """The deadline. Often absent, with the detail in ``notes`` instead."""

    notes: CleanHTMLString | None = None
    """Free text; sometimes carries a date of its own, run together with the
    prose (e.g., 'No filing fee paid.07/23/2026')."""


class CaAppBriefParty(ScrapedData):
    """One party (with its attorneys) credited with filing a brief."""

    name: CleanHTMLString
    """Party name (e.g., 'Randy Copley')."""

    role: CleanHTMLString | None = None
    """Role on the appeal (e.g., 'Defendant and Appellant')."""

    attorneys: list[CleanHTMLString] = []
    """Attorneys named for this party. Empty when self-represented."""

    pro_per: bool = False
    """True when the party is listed as self-represented ('Pro Per')."""


class CaAppBriefNotesCredit(ScrapedData):
    """A party/attorney credit stated in a brief's notes.

    Found on older cases. Lower-fidelity than :class:`CaAppBriefParty`, which
    it usually duplicates, though sometimes it is the only place an attorney
    is named. The values are verbatim and should not be treated as canonical
    names: they use ``Last, First`` order, may be abbreviated to initials
    (``Tone, F.``), may carry trailing parentheticals
    (``Ott, Thomas H. (Rule 40(k).)``), and may name several people
    (``Eisen, Jay-Allen & Boone, Daniel``).
    """

    party: CleanHTMLString | None = None
    """Party name as written. None for attorneys credited without a party."""

    attorneys: list[CleanHTMLString] = []
    """Attorneys credited alongside this party, as written."""


class CaAppBrief(ScrapedData):
    """A brief filing record from the Briefs tab."""

    brief_type: CleanHTMLString
    """Type/description (e.g., 'Opening brief on the merits filed')."""

    date_filed: date | None = None
    """Date the brief was filed. None while the brief is still outstanding."""

    date_due: date | None = None
    """Deadline for a brief not yet filed. None once the brief is filed."""

    filed_by: list[CaAppBriefParty] = []
    """Parties (and their attorneys) associated with the brief.

    Does not include the credits in ``notes_filed_by``.
    """

    notes_filed_by: list[CaAppBriefNotesCredit] = []
    """Party/attorney credits stated in the brief's notes.

    May name an attorney absent from ``filed_by``, but the values are
    lower-fidelity; see :class:`CaAppBriefNotesCredit`.
    """

    notes: CleanHTMLString | None = None
    """Additional notes, excluding the credits in ``notes_filed_by``.

    On the oldest cases this instead continues ``brief_type`` (e.g.,
    'Supplemental brief filed by:' + 'Respondents Cross-Appellants.').
    """


class CaAppDisposition(ScrapedData):
    """Disposition information. Structure differs between SC and CoA.

    For Supreme Court: date + description (e.g., "Opinion: Affirmed").
    For Courts of Appeal: structured fields including type, publication
    status, author, and participants.
    """

    description: CleanHTMLString
    """Disposition description (e.g., 'Voluntary dismissal')."""

    disposition_date: date | None = None
    """Disposition date."""

    disposition_type: CleanHTMLString | None = None
    """E.g., 'Final', 'Partial', 'Vacated'. CoA only."""

    disposition_notes: CleanHTMLString | None = None
    """Text of the order itself (e.g., 'The petition for writ of mandate, filed
    May 2, 2022 ... is denied.'). CoA only."""

    publication_status: CodedPublicationStatus = None
    """Publication status, coded. CoA only.

    None both when the court stated nothing and when it stated something
    :class:`~.vocabularies.CaPublicationStatus` does not cover;
    ``publication_status_raw`` tells the two apart and is always the court's
    own words.
    """

    publication_status_raw: CleanHTMLString | None = None
    """Publication status as the court stated it."""

    author: CleanHTMLString | None = None
    """Opinion author. CoA only."""

    participants: CleanHTMLString | None = None
    """Participating justices. CoA only."""

    case_citation: CleanHTMLString | None = None
    """Case citation if assigned."""


class CaAppAttorney(ScrapedData):
    """Attorney representation record."""

    name: CleanHTMLString
    """Attorney name."""

    firm: CleanHTMLString | None = None
    """Firm or organization name."""

    address: CleanHTMLString | None = None
    """Full address (multi-line joined)."""


class CaAppParty(ScrapedData):
    """A party in the case."""

    name: CleanHTMLString
    """Party name."""

    role: CleanHTMLString | None = None
    """Role in the case (e.g., 'Defendant and Appellant')."""

    address: CleanHTMLString | None = None
    """Party address if provided."""

    attorneys: list[CaAppAttorney] = []
    """Attorneys representing this party. Empty when self-represented."""

    pro_per: bool = False
    """True when the party is listed as self-represented ('Pro Per')."""


class CaAppTrialCourtInfo(ScrapedData):
    """Trial court information from the Trial Court tab (CoA cases)."""

    trial_court_name: CleanHTMLString | None = None
    """E.g., 'San Francisco County Superior Court - Main'."""

    county: CleanHTMLString | None = None
    """County name."""

    trial_court_case_number: str | None = None
    """Trial court case number."""

    trial_court_judge: CleanHTMLString | None = None
    """Name of the trial court judge."""

    judgment_date: date | None = None
    """Trial court judgment date."""


class CaAppCoaCaseLink(ScrapedData):
    """A single Court of Appeal case linked from an SC Lower Court tab."""

    district_division: CleanHTMLString | None = None
    """Court of Appeal district/division (e.g., 'Fourth Appellate District, Division Three')."""

    docket_number: str | None = None
    """Court of Appeal case number (e.g., 'G001513')."""

    case_link: str | None = None
    """URL to the Court of Appeal case page."""

    is_lead: bool = False
    """Whether this is the lead CoA case."""


class CaAppTrialCourtRef(ScrapedData):
    """One trial-court matter underlying a Supreme Court case."""

    name: CleanHTMLString | None = None
    """Trial court name, e.g. 'Fresno County Superior Court - Main'."""

    case_number: str | None = None
    """Trial court case number."""

    is_lead: bool = False
    """Whether the site marks this matter '(lead)' among consolidated ones."""


class CaAppLowerCourtInfo(ScrapedData):
    """Lower court information from the Lower Court tab (SC cases).

    An SC case may have multiple linked CoA cases and multiple trial
    courts (e.g., consolidated appeals from different lower courts).
    """

    coa_cases: list[CaAppCoaCaseLink] = []
    """Court of Appeal cases linked from this SC case."""

    coa_disposition: CleanHTMLString | None = None
    """CoA disposition (e.g., 'Affirmed in full')."""

    coa_disposition_date: date | None = None
    """CoA disposition date."""

    trial_courts: list[CaAppTrialCourtRef] = []
    """Trial court matters underlying this SC case."""


class CaAppCrossReferencedCase(ScrapedData):
    """A related case listed under "Cross Referenced Cases"."""

    docket_number: str
    """The related case's number (e.g., 'S168103')."""

    case_name: CleanHTMLString | None = None
    """Caption as printed beside the link (e.g., 'LUCAS (DAVID ALLEN) ON H.C.')."""

    case_link: str | None = None
    """URL of the related case's summary page."""


class CaDocumentType(StrEnum):
    """What a :class:`CaDocument` is, as opposed to what file format it is in."""

    OPINION = "opinion"
    ORDER = "order"


class CaOpinionCollection(StrEnum):
    """Which ``courts.ca.gov`` collection an opinion file is served from.

    This records *where the court hosts the file*, which is **not** the same as
    whether the opinion was published: published opinions are sometimes served
    from ``nonpub``, and unpublished ones from ``revpub``.
    ``CaAppDisposition.publication_status`` is the authoritative signal for
    publication.

    An unrecognised collection becomes ``UNKNOWN``; its name is recoverable
    from ``CaDocument.source_url``.
    """

    NONPUB = "nonpub"
    """Unpublished-opinion collection. The bulk of Court of Appeal files."""

    PUBLISHED_AFTER_REVIEW = "revpub"
    """Published following a grant of review."""

    UNPUBLISHED_AFTER_REVIEW = "revnppub"
    """Not published following a grant of review."""

    ARCHIVE = "archive"
    """Archived opinions. The bulk of Supreme Court files, but also used by the
    Courts of Appeal."""

    DOCUMENTS = "documents"
    """Generic document collection."""

    UNKNOWN = "unknown"
    """A collection this vocabulary does not cover."""

    @classmethod
    @override
    def _missing_(cls, value: object) -> CaOpinionCollection:
        """Map any unrecognised segment to ``UNKNOWN`` instead of raising."""
        return cls.UNKNOWN


class CaDocument(ScrapedData):
    """A document archived from a case summary page.

    Matches its ``CaAppDocket`` on ``docket_number`` + ``court``. One instance
    per file, so a case offering its opinion as both PDF and DOC produces two
    records.
    """

    docket_number: str
    """Case number (e.g., 'A081492'), matches CaAppDocket.docket_number."""

    court: CaCourtIdString
    """Court id string, matches CaAppDocket.court."""

    document_type: CaDocumentType
    """What kind of document this is (opinion or order)."""

    file_format: str
    """File extension, lowercased (e.g., 'pdf', 'doc', 'docx')."""

    source_collection: CaOpinionCollection | None = None
    """Which ``courts.ca.gov`` opinion collection served the file.

    None when the file is not served from an opinion collection, as with court
    orders.
    """

    source_url: str
    """Original URL the file was downloaded from."""

    local_path: str | None = None
    """Path to the downloaded file. None if the download was skipped."""


class CaOpinionEvidence(StrEnum):
    """What showed that a published opinion exists, on a docket with no file."""

    PUBLICATION_STATUS = "publication_status"
    """A Court of Appeal disposition whose Publication Status says published."""

    OPINION_DISPOSITION = "opinion_disposition"
    """A Supreme Court disposition whose description records an opinion
    ("Opinion: Reversed"). The Supreme Court states no publication status; its
    opinions are published as a matter of course."""


class CaUnavailableOpinion(ScrapedData):
    """A published opinion the site records but offers no file for.

    The docket's disposition says the opinion was published (or partially
    published), but there is no corresponding ``CaDocument``. courts.ca.gov
    only serves opinion files for a limited window; older published opinions
    live in the Official Reports instead.

    Carries what is needed to find the opinion elsewhere, ``case_citation``
    being the most useful when present. Matches its ``CaAppDocket`` on
    ``docket_number`` + ``court``.
    """

    docket_number: str
    """Case number, matches CaAppDocket.docket_number."""

    court: CaCourtIdString
    """Court id string, matches CaAppDocket.court."""

    evidence: CaOpinionEvidence
    """Which signal showed a published opinion exists."""

    publication_status: CodedPublicationStatus = None
    """The disposition's publication status, coded (e.g. ``SIGNED_PUBLISHED``).

    CoA only. When set, a member whose ``published`` is true.
    """

    publication_status_raw: CleanHTMLString | None = None
    """Publication status as the court stated it."""

    case_name: HarmonizedCaseName | None = None
    """Case caption."""

    case_citation: CleanHTMLString | None = None
    """Official Reports citation, when the site states one. The best handle for
    retrieving the opinion from elsewhere."""

    disposition_description: CleanHTMLString | None = None
    """What the court did (e.g. 'Affirmed in full')."""

    disposition_date: date | None = None
    """Date of the disposition -- in practice the opinion's date."""

    disposition_type: CleanHTMLString | None = None
    """E.g. 'Final'."""

    author: CleanHTMLString | None = None
    """Authoring justice."""

    participants: CleanHTMLString | None = None
    """Participating justices."""

    date_filed: date | None = None
    """Docket filing date."""

    date_terminated: date | None = None
    """Docket completion date."""

    trial_court_case_numbers: list[str] = []
    """Trial court case numbers, for cross-referencing against other sources."""

    supreme_court_case_number: str | None = None
    """Supreme Court case number, when review was sought."""

    source_url: str | None = None
    """The case summary page this was observed on."""


class CaAppDocket(ScrapedData):
    """A complete California appellate case docket."""

    # Identifiers
    docket_number: str
    """Case number (e.g., 'S295804', 'A170000')."""

    court: CaCourtIdString
    """Court id string (e.g., 'cal', 'calctapp1d'); see ``CaCourtIdString``."""

    # Case metadata
    case_name: HarmonizedCaseName
    """Case caption (e.g., 'PEOPLE v. SMITH')."""

    case_type: CleanHTMLString | None = None
    """Case category (SC) or case type (CoA)."""

    division: CleanHTMLString | None = None
    """Division number or name (e.g., '4', 'SF').

    On the Supreme Court this is a sitting location (SF, LA, SD, FR, SA). On
    the First and Second Districts it is a division number, or on some older
    cases a letter (``p``, ``a``, ``v``). None on the other courts: the Fourth
    District's divisions are carried by ``court``, and the Third, Fifth and
    Sixth have none.
    """

    date_filed: date | None = None
    """Filing date (CoA) or start date (SC)."""

    date_terminated: date | None = None
    """Completion date. CoA only."""

    case_status: CleanHTMLString | None = None
    """Case status (e.g., 'closed; remittitur issued'). SC only."""

    date_argued: str | None = None
    """Oral argument date/time, raw text. CoA only.

    The Fourth District, Division 2 never states this, even for cases with an
    oral-argument docket entry.
    """

    issues: CleanHTMLString | None = None
    """Issues text. SC only."""

    case_citation: CleanHTMLString | None = None
    """Case citation if assigned."""

    # Related case numbers
    coa_case_numbers: list[str] = []
    """Court of Appeal case numbers linked from SC case."""

    cross_referenced_cases: list[CaAppCrossReferencedCase] = []
    """Related cases from the "Cross Referenced Cases" block."""

    supreme_court_case_number: str | None = None
    """Supreme Court case number linked from a CoA case, when review was
    sought. The reciprocal of ``coa_case_numbers``."""

    trial_court_case_numbers: list[str] = []
    """Trial court case numbers associated with this case.

    Usually one entry; several when lower-court matters were consolidated
    under a single docket.
    """

    entries: list[CaAppDocketEntry] = []
    """Docket entries from the Register of Actions -- things that happened."""

    scheduled_actions: list[CaAppScheduledAction] = []
    """Outstanding deadlines from the CoA "Future Scheduled Actions" tab.

    Always empty on the Supreme Court and the Third and Fifth Districts, which
    do not publish this tab.
    """

    briefs: list[CaAppBrief] = []
    """Brief filings."""

    dispositions: list[CaAppDisposition] = []
    """Disposition records."""

    parties: list[CaAppParty] = []
    """Parties and their attorneys."""

    trial_court_info: CaAppTrialCourtInfo | None = None
    """Trial court details. CoA only."""

    lower_court_info: CaAppLowerCourtInfo | None = None
    """Lower court details. SC only."""

    source_url: str | None = None
    """URL of the case summary page."""

    source_entry_point: str | None = None
    """Entry point used to reach this docket (e.g., 'dockets_by_number')."""

    subscription_urls: list[str] = []
    """URLs to subscribe to e-mail notifications for this case."""
