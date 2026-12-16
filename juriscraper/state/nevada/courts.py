from enum import StrEnum


class NevadaCourtID(StrEnum):
    """
    Standardized IDs for Nevada courts.
    """


NEVADA_COURT_EXTERNAL_ID_MAP: dict[str, NevadaCourtID] = {}
