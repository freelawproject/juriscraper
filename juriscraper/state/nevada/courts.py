from enum import StrEnum


class NevadaCourtID(StrEnum):
    """Standardized IDs for Nevada courts."""

    SUPREME_COURT = "nev"
    COA = "nevapp"
    DISTRICT_1 = "nevdistct1"
    DISTRICT_2 = "nevdistct2"
    DISTRICT_3 = "nevdistct3"
    DISTRICT_4 = "nevdistct4"
    DISTRICT_5 = "nevdistct5"
    DISTRICT_6 = "nevdistct6"
    DISTRICT_7 = "nevdistct7"
    DISTRICT_8 = "nevdistct8"
    DISTRICT_9 = "nevdistct9"
    DISTRICT_10 = "nevdistct10"
    DISTRICT_11 = "nevdistct11"
    JUSTICE_COURT = "nevjc"
    MUNICIPAL = "nevcityct"


NEVADA_COURT_EXTERNAL_ID_MAP: dict[str, NevadaCourtID] = {
    "1": NevadaCourtID.SUPREME_COURT,
    "2": NevadaCourtID.COA,
}
