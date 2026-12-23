from typing import Annotated

from pydantic import AfterValidator

from juriscraper.lib.html_utils import clean_html
from juriscraper.lib.string_utils import harmonize

# These run after ``str`` validation so that a missing value is reported as a
# ValidationError: ``clean_html(None)`` raises a TypeError, and
# ``harmonize(None)`` returns the string "None".
CleanString = Annotated[str, AfterValidator(clean_html)]
HarmonizedCaseName = Annotated[str, AfterValidator(harmonize)]
