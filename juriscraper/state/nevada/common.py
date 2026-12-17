import re
from typing import Annotated

from pydantic import AfterValidator
from pydantic_core import PydanticCustomError

NEVADA_DN_RE = re.compile(r"\d{1,5}(?:-COA)?")


def nevada_docket_number_validator(dn: str) -> str:
    """
    Validates that Nevada docket numbers are a recognized format, raising
    an exception if they are not.

    :param dn: Nevada docket number

    :return: Nevada docket number unchanged
    """

    if not NEVADA_DN_RE.fullmatch(dn):
        raise PydanticCustomError(
            "nevada_docket_number_validator",
            "Unrecognized Florida docket number format: {dn}.",
            {"dn": dn},
        )

    return dn


NevadaDocketNumber = Annotated[
    str, AfterValidator(nevada_docket_number_validator)
]
