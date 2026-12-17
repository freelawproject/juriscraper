"""
Defines common schemas for output of state docket parser. Individual parsers
may output additional data, but all should output at least the data defined
here in this format.
"""

from datetime import date
from enum import StrEnum
from typing import Any, Generic, TypeVar, final

from pydantic import BaseModel, Field

_DeserializableT = TypeVar("_DeserializableT", bound="Deserializable")


@final
class DeserializableContext:
    """
    This is validation context provided by `Deserializable.deserialize()`.
    Roughly, this signifies that the data being parsed has been serialized
    previously by `model_dump_json()`. Validators may use this to vary their
    behavior. The class is empty, because its presence is a sufficient signal.
    """


class Deserializable(BaseModel):
    """Indicates a Pydantic model which can be deserialized from the output of
    a `model_dump` method."""

    @classmethod
    def deserialize(
        cls: type[_DeserializableT], text: str
    ) -> _DeserializableT:
        """Deserialize a JSON string into an instance of this model."""
        return cls.model_validate_json(
            text,
            context=DeserializableContext(),
            by_name=True,
        )


class Document(BaseModel):
    """
    Represents a docket entry attachment.

    :ivar url: The URL the attachment can be downloaded from.
    """

    url: str


class DocketEntryType(StrEnum):
    """
    Represents the type of docket entries.
    """

    UNKNOWN = "unknown"
    """A docket entry whose type cannot be determined."""
    BRIEF = "brief"
    """Brief entry type"""
    DISPOSITION = "disposition"
    """Disposition entry type"""
    EVENT = "event"
    """Event entry type"""
    LETTER = "letter"
    """Letter entry type"""
    MOTION = "motion"
    """Motion entry type"""
    NOTICE = "notice"
    """Notice entry type"""
    ORDER = "order"
    """Order entry type"""
    EXHIBIT = "exhibit"
    """Order entry type"""
    PROCEDURAL = "procedural"
    """Procedural entry type"""
    APPENDIX = "appendix"
    """Appendix entry type (typically documents supporting another entry)"""
    PETITION = "petition"
    """Petition entry type"""
    UNASSIGNED = "unassigned"
    """Unassigned entry type. Indicates parser needs to be updated."""


_DocketEntryDocument = TypeVar("_DocketEntryDocument", bound=Document)


class DocketEntry(Deserializable, Generic[_DocketEntryDocument]):
    """
    Represents a single docket entry.

    :ivar date_filed: The date this docket entry was filed with the court.
    :ivar attachments: Documents attached to this entry.
    :ivar entry_type: The type of this entry.
    """

    date_filed: date
    attachments: list[_DocketEntryDocument]
    entry_type: DocketEntryType = Field(frozen=True)


class TransferDirection(StrEnum):
    """
    Represents the direction of a docket transfer.
    """

    INBOUND = "inbound"
    """A transfer into this court."""
    OUTBOUND = "outbound"
    """A transfer out of this court."""


class TransferReason(StrEnum):
    """
    Represents the reason for transferring a docket.
    """

    APPEAL = "appeal"
    """The case was appealed to a higher court."""
    WORKLOAD = "workload"
    """The case was moved to balance workload between courts at the same level"""
    JURISDICTION = "jurisdiction"
    """The case was moved for jurisdictional reasons."""
    UNKNOWN = "unknown"
    """A transfer reason could not be determined by the parser."""


class DocketTransfer(Deserializable):
    """
    Represents a transfer of a docket from one court to another.

    :ivar direction: Whether the docket is being transferred into or out of the court.
    :ivar reason: The reason for transferring the docket.
    :ivar court_id: The ID of the court this docket is being transferred to or from.
    :ivar docket_number: The docket number in the origin or destination court.
    """

    direction: TransferDirection
    reason: TransferReason
    court_id: str
    docket_number: str


class Representative(Deserializable):
    """
    Someone representing a party in a case (e.g. an attorney).

    :ivar name: The name of the representative.
    """

    name: str


class PartyType(StrEnum):
    """
    The type of party in a case (e.g. plaintiff, defendant, the state, etc.).
    """

    UNKNOWN = "unknown"
    """The party's type cannot be determined by the parser."""
    APPELLANT = "appellant"
    """Appellant party type"""
    PETITIONER = "petitioner"
    """Petitioner party type"""
    APPELLEE = "appellee"
    """Appellee party type"""
    RESPONDENT = "respondent"
    """Respondent party type"""
    COURT = "court"
    "Party type for court staff"
    RPI = "rpi"
    """Real party in interest"""
    BAR = "bar"
    """The bar"""
    AMICUS = "amicus"
    """Party filing an amicus brief"""
    UNASSIGNED = "unassigned"
    """Unassigned party type. Indicates parser needs to be updated."""


_PartyRepresentative = TypeVar("_PartyRepresentative", bound=Representative)


class Party(Deserializable, Generic[_PartyRepresentative]):
    """
    A party in a case.

    :ivar name: The name of the party.
    :ivar party_type: The type of the party.
    :ivar representatives: The representatives of the party.
    """

    name: str
    party_type: PartyType = Field(frozen=True)
    representatives: list[_PartyRepresentative]


class DocketType(StrEnum):
    """
    The type of docket.
    """

    UNKNOWN = "unknown"
    """The docket type cannot be determined by the parser."""
    CIVIL = "civil"
    """Civil cases"""
    CRIMINAL = "criminal"
    """Criminal cases"""
    FAMILY = "family"
    """Family cases"""
    JUVENILE = "juvenile"
    """Juvenile cases"""
    PROBATE = "probate"
    """Probate cases"""
    ADMINISTRATIVE = "administrative"
    """Administrative cases"""
    DEATH_APPEAL = "death_appeal"
    """Death penalty appeal cases"""
    NOTICE = "notice"
    """Dockets which are just notices"""
    ORDER = "order"
    """Orders by the court (e.g. writs)"""
    PETITION = "petition"
    """Dockets which are petitions to the court"""
    BAR = "bar"
    """Bar proceedings including investigations and discipline"""
    CERTIFIED_QUESTION = "question"
    """Certified question of law"""
    UNASSIGNED = "unassigned"
    """Unassigned entry type. Indicates parser needs to be updated."""


_DocketDocketTransfer = TypeVar("_DocketDocketTransfer", bound=DocketTransfer)
_DocketDocketEntry = TypeVar("_DocketDocketEntry", bound=DocketEntry[Any])
_DocketParty = TypeVar("_DocketParty", bound=Party[Any])


class Docket(
    Deserializable,
    Generic[_DocketDocketTransfer, _DocketDocketEntry, _DocketParty],
):
    """
    Represents one docket in one court.

    :ivar court_id: The ID of the court the docket is in.
    :ivar docket_number: The docket number assigned by the court.
    :ivar case_name: A (potentially) shortened version of the full case name.
    :ivar case_name_full: The full case name with minimal modifications.
    :ivar case_name_short: The case name after being processed by `CaseNameTweaker`
    :ivar date_filed: The date this docket was filed with the court if available.
    :ivar transfers: Transfers of this docket to and from the court.
    :ivar entries: Docket entries that have been filed in this case.
    :ivar parties: Parties in this case.
    :ivar docket_type: The type of this case.
    """

    court_id: str = Field(frozen=True)
    docket_number: str
    case_name: str
    case_name_full: str
    case_name_short: str
    date_filed: date | None = Field(frozen=True)
    transfers: list[_DocketDocketTransfer]
    entries: list[_DocketDocketEntry]
    parties: list[_DocketParty]
    docket_type: DocketType = Field(frozen=True)
