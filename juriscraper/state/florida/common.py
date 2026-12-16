import re
from datetime import date, datetime

from pydantic_core import PydanticCustomError

FLORIDA_DN_RE = re.compile(r"(?:[1-6]D|SC)\d{4}-\d{4,5}")


def florida_docket_number_validator(dn: str) -> str:
    """
    Validates that Florida docket numbers are a recognized format, raising
    an exception if they are not.

    :param dn: Florida docket number

    :return: Florida docket number unchanged
    """

    if not FLORIDA_DN_RE.fullmatch(dn):
        raise PydanticCustomError(
            "florida_docket_number_validator",
            "Unrecognized Florida docket number format: {dn}.",
            {"dn": dn},
        )

    return dn


def datetime_str_to_date_validator(i: str) -> date:
    """
    Pydantic validator to extract the date component of a datetime string,
    discarding the time because Pydantic refuses to do that.

    :param i: The datetime string.
    :return: The date component.
    """
    return datetime.fromisoformat(i).date()
