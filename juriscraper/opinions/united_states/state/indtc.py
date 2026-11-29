"""
Scraper for Indiana Tax Court
CourtID: indtc
Court Short Name: Ind. Tax.
Auth: Jon Andersen <janderse@gmail.com>
Reviewer: mlr
History:
    2014-09-03: Created by Jon Andersen
"""

import re
from datetime import date

from typing_extensions import override

from juriscraper.opinions.united_states.state import ind
from juriscraper.OpinionSite import ExtractedMetaData


class Site(ind.Site):
    page_court_id = "9550"
    first_opinion_date = date(2009, 12, 17)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.court_name = "Tax Court"
        self.status = "Unknown"

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract publication status

        :param scraped_text: Text of scraped content
        :return: metadata
        """
        if re.findall(r"\bNOT FOR PUBLICATION\b", scraped_text):
            status = "Unpublished"
        elif re.findall(r"\bFOR PUBLICATION\b", scraped_text):
            status = "Published"
        else:
            status = "Unknown"
        metadata: ExtractedMetaData = {
            "OpinionCluster": {
                "precedential_status": status,
            },
        }
        return metadata
