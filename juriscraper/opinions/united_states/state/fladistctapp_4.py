# Scraper for Florida 4th District Court of Appeal Per Curiam
# CourtID: flaapp4
# Court Short Name: flaapp4

import re

from typing_extensions import override

from juriscraper.lib.string_utils import harmonize, titlecase
from juriscraper.opinions.united_states.state import fladistctapp_1
from juriscraper.OpinionSite import ExtractedMetaData


class Site(fladistctapp_1.Site):
    scopes = "fourth_district_court_of_appeal"
    site_access = "4dca"
    # Dependency and parental-rights opinions often have no `case_style` in
    # the search results. Keep them and read the case name from the first
    # page of the PDF in `extract_from_text`.
    placeholder_name = "Placeholder case name"

    caption_regex = re.compile(
        r"DISTRICT\s+COURT\s+OF\s+APPEAL\s+OF\s+THE\s+STATE\s+OF\s+FLORIDA"
        r"\s+FOURTH\s+DISTRICT\s+"
        r"(?P<caption>.+?)"
        r"\n\s*(?:Case\s+)?Nos?\.\s*4D\d{2,4}-\d+",
        re.IGNORECASE | re.DOTALL,
    )
    role_line_regex = re.compile(
        r"^(?:(?:Cross[- ])?(?:Appellants?|Appellees?|Petitioners?|"
        r"Respondents?|Plaintiffs?|Defendants?|Intervenors?|Relators?|"
        r"Movants?|Amicus\s+Curiae)"
        r"(?:\s*(?:/|,|and)\s*(?:Cross[- ])?(?:Appellants?|Appellees?|"
        r"Petitioners?|Respondents?|Plaintiffs?|Defendants?|Intervenors?|"
        r"Relators?|Movants?))*)[.,;:\s]*$",
        re.IGNORECASE,
    )

    @classmethod
    def _clean_party_side(cls, block: str) -> str:
        """Drop role lines like 'Appellant,' and join the party name lines."""
        lines = [
            line.strip()
            for line in block.splitlines()
            if line.strip() and not cls.role_line_regex.match(line.strip())
        ]
        return re.sub(r"\s+", " ", " ".join(lines)).strip(" ,;")

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Read the case name from the top of a Fourth DCA opinion.

        :param scraped_text: text of the opinion PDF
        :return: case name fields for CourtListener, or an empty dict
        """
        match = self.caption_regex.search(scraped_text[:2000])
        if not match:
            return {}

        caption = match.group("caption").strip()
        sides = re.split(r"(?im)^\s*v(?:s)?\.?\s*$", caption, maxsplit=1)
        if len(sides) == 2:
            left = self._clean_party_side(sides[0])
            right = self._clean_party_side(sides[1])
            if not left or not right:
                return {}
            raw_name = f"{left} v. {right}"
        else:
            raw_name = self._clean_party_side(sides[0])
            if not raw_name:
                return {}

        name = harmonize(titlecase(raw_name.upper())).strip(" ,;")
        if not name or len(name) > 500:
            return {}

        return {
            "OpinionCluster": {"case_name": name},
            "Docket": {"case_name": name},
        }
