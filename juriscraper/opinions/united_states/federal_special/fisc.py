import re
from urllib.parse import urljoin

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # Match how the title starts, since party filings and orders may mention an
    # opinion later on: "Government's Response to the [...] Opinion and Order"
    opinion_title_regex = re.compile(
        r"^"
        # Any number of docket numbers: "Misc. 13-08 Opinion", "FISCR Misc. 20-02
        # Opinion", "BR 15-77, BR 15-78 Opinion"
        r"(?:(?:(?:FISCR?|Misc\.?|BR|No\.)\s*)*[\d-]+[\s,&]+)*"
        # Any number of qualifiers: "Amended Memorandum Opinion"
        r"(?:(?:amended|corrected|memorandum|redacted|declassified|supplemental"
        r"|en\s+banc)\s+)*"
        # Document type
        r"(?:"
        # "Opinion", "Opinion and Order"; but not "Opinions"
        r"opinion\b"
        r"|"
        # "Memorandum and Order", "Memorandum and Primary Order"
        r"memorandum\s+and\s+(?:\w+\s+)?order\b"
        r")",
        re.IGNORECASE,
    )

    # What follows a caption line to its right: the docket number or a ")" border
    docket_column_regex = re.compile(r"(?<=\S)(?:\s{3,}|\s+\)|\s+Docket No).*")

    # Case-sensitive, to ignore clerk stamps: "In re Opinions & Orders [...]"
    caption_regex = re.compile(
        # The PDF text may lose spaces: "IN REAPPLICATION OF [...]"
        r"^\s*IN\s?RE:?\s*(?P<name>[A-Z].{,300}?)"
        # The caption ends at the first line that is...
        r"^(?:"
        # a heading: "OPINION AND ORDER", "MEMORANDUM OPINION", "ORDER"
        r"\W*(?:[A-Z]+ )?(?:OPINION\b|MEMORANDUM\b|ORDER$)"
        r"|"
        # the caption of another docket
        r"\s*IN RE\b"
        r"|"
        # normal text, since captions are uppercase
        r"[^\n]*[a-z]{3}"
        r")",
        re.MULTILINE | re.DOTALL,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = "https://www.fisc.uscourts.gov/public-filings"
        self.status = "Published"
        self.back_scrape_iterable = ["placeholder"]
        self.do_backscrape = False
        # Opinions are rare; the first page usually has none
        self.should_have_results = False

    @override
    async def _process_html(self) -> None:
        """Parse HTML into case objects

        Columns: date filed | date posted | public filing | docket(s) | file

        :return None
        """
        if self.html is None:
            return

        for row in self.html.xpath("//tr[td/a]"):
            filing_name = row.xpath("string(td[3])").strip()
            if not self.opinion_title_regex.search(filing_name):
                if "opinion" in filing_name.lower():
                    logger.info(
                        "%s: skipping non-opinion filing: %s",
                        self.court_id,
                        filing_name,
                    )
                continue

            # The docket cell is empty for filings that were never docketed:
            # "Order" (2017-04-25, "Not Docketed/Leave Denied") and
            # "FISC Rules of Procedure" (2010-11-01). It may also hold many
            # docket links, so take the text of the whole cell
            docket = row.xpath("string(td[4])").strip()

            filename = row.xpath("string(td[5])").strip()

            if self.skip_record(docket, filename):
                continue

            # Expected format: "Wed, 06/26/2013" (weekday, MM/DD/YYYY)
            date_filed = row.xpath("string(td[1])").strip()
            url = row.xpath("string(td[5]//a/@href)").strip()

            # No empty values seen in the date and file columns, but a record
            # is unusable without them
            if not date_filed or not url:
                logger.error(
                    "%s: skipping row with empty date or file URL: %s",
                    self.court_id,
                    filing_name,
                )
                continue

            self.cases.append(
                {
                    "date": date_filed.split(",")[-1],
                    "docket": docket,
                    "name": filing_name,
                    "url": url,
                }
            )

        next_page = self.html.xpath("//a[@title='Go to next page']/@href")
        if self.do_backscrape and next_page:
            # Perform download since we are not yielding a site for each
            # element in the backscrape iterable
            self.url = urljoin(self.url, next_page[0])
            self.html = await self._download()
            await self._process_html()

    def skip_record(self, docket: str, filename: str) -> bool:
        """Check if a record belongs to 'FISCR'

        :param docket: docket number
        :param filename: name of the linked file

        :return: True if record should be skipped
        """
        return "FISCR" in docket or "FISCR" in filename

    async def _download_backwards(self, d) -> None:
        """Start from second page up to last page

        :return None
        """
        self.do_backscrape = True
        self.url = "https://www.fisc.uscourts.gov/public-filings?page=1"

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Extract the case name from the caption

        The listing page only has document titles, like "Opinion and Order"

        :param scraped_text: Text of scraped content
        :return: Dict in the format expected by courtlistener, containing the
            case name; empty if there is no readable caption
        """
        text = "\n".join(
            self.docket_column_regex.sub("", line)
            for line in scraped_text.splitlines()
        )
        match = self.caption_regex.search(text)
        if not match:
            return {}

        raw_name = re.sub(r"\s+", " ", match["name"]).strip(" .,~-)")
        case_name = f"In re {titlecase(raw_name.lower())}"
        case_name = re.sub(r"\bFbi\b", "FBI", case_name)
        case_name = re.sub(r"\bFisc\b", "FISC", case_name)

        # Also replace the short name, which was built from the document title
        names = {
            "case_name": case_name,
            "case_name_short": self.cnt.make_case_name_short(case_name),
        }
        return {"Docket": names, "OpinionCluster": dict(names)}
