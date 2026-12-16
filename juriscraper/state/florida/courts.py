from enum import StrEnum


class FloridaCourtID(StrEnum):
    """
    Standardized IDs for Florida courts.
    """

    SUPREME_COURT = "flsc"
    """Florida Supreme Court"""
    FIRST_COA = "flca01"
    """Florida First Court of Appeals"""
    SECOND_COA = "flca02"
    """Florida Second Court of Appeals"""
    THIRD_COA = "flca03"
    """Florida Third Court of Appeals"""
    FOURTH_COA = "flca04"
    """Florida Fourth Court of Appeals"""
    FIFTH_COA = "flca05"
    """Florida Fifth Court of Appeals"""
    SIXTH_COA = "flca06"
    """Florida Sixth Court of Appeals"""
    CIRCUIT = "flcrct"
    """Florida circuit courts"""
    COUNTY = "flcnty"
    """Florida county courts"""
    ADMINISTRATIVE_AGENCY = "fladma"
    """Florida administrative agencies (used as a value in the originating court info)."""
    DOAH = "fldoah"
    """Florida Division of Administrative Hearings"""
    COMPENSATION_CLAIMS = "flcomp"
    """Florida Office of the Judges of Compensation Claims"""
    US_COA = "uscoa"
    """United States Court of Appeals"""
    UNKNOWN = "flunknown"
    """Unknown Florida court"""
    UNASSIGNED = "unassigned"
    """Unassigned court. Indicates parser needs to be updated."""


FLORIDA_COURT_EXTERNAL_ID_MAP: dict[str, FloridaCourtID] = {
    "1": FloridaCourtID.SUPREME_COURT,
    "2": FloridaCourtID.FIRST_COA,
    "3": FloridaCourtID.SECOND_COA,
    "4": FloridaCourtID.THIRD_COA,
    "5": FloridaCourtID.FOURTH_COA,
    "6": FloridaCourtID.FIFTH_COA,
    "7": FloridaCourtID.SIXTH_COA,
}
