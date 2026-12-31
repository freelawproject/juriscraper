"""Scraper for Superior Court of Guam
CourtID: superctguam
Court Short Name: Superior Court of Guam
Author: Gianfranco Huaman
History:
  2026-06-24: Created by Gianfranco Huaman
  2026-12-18: Read the page layout in use since August 2026 (#2509)
"""

import re
from datetime import date
from urllib.parse import urljoin

from dateutil import parser
from dateutil.parser import ParserError
from lxml.html import HtmlElement
from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.opinions.united_states.territories import guam


class Site(guam.Site):
    base_url = "https://guamcourts.gov/courts-council/superior-court/decisions-and-orders"
    legacy_url = "https://guamcourts.gov/legacydata/superior-court-decisions"
    legacy_get_items_type = "SUPDO"

    first_opinion_date = date(2009, 1, 1)
    # Normalize mojibake whitespace before parsing
    mojibake_re = re.compile(r"[\xa0\xc2]+")
    # One or more dockets (CF0514-19, CF0427-24-01, cv0748-18) joined by "&",
    # "and", "-and-", a comma, ";" or "/", then the case name. A stray ">" or
    # other punctuation can follow the docket
    _docket = r"[A-Z]{2}-?\d{3,4}-\d{2}(?:-\d{2})?(?!\d)"
    docket_and_name_re = re.compile(
        rf"^(?P<docket>{_docket}(?:\s*(?:,|;|/|&|and|-and-)?\s*{_docket})*)"
        r"[\s>,:;/&\u2013\u2014-]*(?P<name>.*)$",
        re.IGNORECASE,
    )
    posted_re = re.compile(
        r"posted\s*:?\s*(?P<date>\d{1,2}\s*[/-]\s*\d{1,2}\s*[/-]\s*\d{2,4})",
        re.IGNORECASE,
    )
    # Matches an anchor href that points to a PDF, whatever its case
    pdf_xpath = 'contains(translate(@href, "PDF", "pdf"), ".pdf")'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.status = "Unknown"

    @override
    def _process_html(self) -> None:
        """Process the current-year decisions and orders page

        The page was redesigned in August 2026. Every decision is a PDF
        anchor holding the description and the decision date. The docket and
        case name are plain text before it, and the posted date comes first,
        on the same ``<br>``-separated lines::

            Posted: 12/18/2026<br>
            CV0380-26,   Villacorta v. Blakley<br>
            <a href="...pdf">D&O Re Def.'s Mot. ..., 12-17-2026</a>

        The markup around that text varies from row to row, so we ignore it
        and read the text. Seen so far:

        - The posted date is split over two spans ("Posted: 11/30" and
          "/2026"), or sits in a single span, or in none
        - Rows without a posted date
        - The docket in a ``span.CaseNumber``, or the docket and the case
          name together in one span, or no span at all
        - A stray ``>`` after the docket
        - A span inside the anchor
        - A last digit of the decision date left outside the anchor
        - Several decisions in one ``<p>``, separated by ``<br><br>``

        Docket formats seen:

            CV0380-26
            CF0514-19 & CF0563-20 & CM0278-21
            CM0142-19-and-CF0427-19

        :return: None
        """
        paragraphs = self.html.xpath(
            '//div[contains(@class, "field--name-body")]'
            f"//p[.//a[{self.pdf_xpath}]]"
        )
        html = self.html
        num_links = (
            len(
                html.xpath(
                    '//div[contains(@class, "field--name-body")]'
                    f"//a[{self.pdf_xpath}]"
                )
            )
            if html is not None
            else 0
        )
        for paragraph in paragraphs:
            tokens: list[str | HtmlElement] = []
            self._flatten(paragraph, tokens)
            self._process_tokens(tokens)

        # Every PDF link is a decision. Links the parser did not see, like
        # rows that are no longer in a <p>, must not go unnoticed (#2509)
        if num_links != len(self.cases):
            logger.error(
                "superctguam: found %s PDF links but parsed %s decisions",
                num_links,
                len(self.cases),
            )

    def _flatten(
        self, node: HtmlElement, tokens: list[str | HtmlElement]
    ) -> None:
        """Flatten a paragraph into text, line breaks and PDF anchors

        :param node: the element to flatten
        :param tokens: the list to append to: text, ``"\\n"`` for each
            ``<br>``, and each PDF anchor as an element, in document order
        :return: None
        """
        if node.text:
            tokens.append(node.text)
        for child in node:
            if not isinstance(child.tag, str):
                pass  # an HTML comment
            elif child.tag == "br":
                tokens.append("\n")
            elif (
                child.tag == "a"
                and ".pdf" in (child.get("href") or "").lower()
            ):
                tokens.append(child)
            else:
                self._flatten(child, tokens)
            if child.tail:
                tokens.append(child.tail)

    def _process_tokens(self, tokens: list[str | HtmlElement]) -> None:
        """Turn the tokens of one paragraph into cases

        Each PDF anchor ends a decision. What came before it, back to the
        previous anchor, is the posted date, docket and case name.

        :param tokens: the output of `_flatten`
        :return: None
        """
        header = ""
        previous = ("", "", "")
        for index, token in enumerate(tokens):
            if isinstance(token, str):
                header += token
                continue

            description = token.text_content()
            # Text after the link, up to the next line break or link, is part
            # of the description: the date can sit in a span after the link,
            # or lose its last digit to the text after it
            next_index = index + 1
            while next_index < len(tokens):
                following = tokens[next_index]
                if not isinstance(following, str) or following == "\n":
                    break
                description += following
                tokens[next_index] = ""
                next_index += 1

            link_name = ""
            if self._is_old_layout(header):
                # The docket sits right before the link, which holds the case
                # name; the description and date are on the next line
                link_name = self._clean(description)
                description = ""
                if next_index < len(tokens) and tokens[next_index] == "\n":
                    next_index += 1
                    while next_index < len(tokens):
                        following = tokens[next_index]
                        if not isinstance(following, str) or following == "\n":
                            break
                        description += following
                        tokens[next_index] = ""
                        next_index += 1

            previous = self._add_case(
                header, description, token.get("href", ""), previous, link_name
            )
            header = ""

    def _is_old_layout(self, header: str) -> bool:
        """Tell if a link is laid out like the page before August 2026

        Then: ``<span>CM0341-25</span>, <a>People v. Tapar</a><br>D&O ...``.
        Now the docket and name are on their own line, before the link.

        :param header: the text before the link
        :return: True if the link follows a docket on the same line
        """
        last_line = self._clean(header.rsplit("\n", 1)[-1])
        if posted := self.posted_re.match(last_line):
            last_line = last_line[posted.end() :].strip()
        match = self.docket_and_name_re.match(last_line)
        return bool(match and not match.group("name"))

    def _add_case(
        self,
        header: str,
        description: str,
        href: str,
        previous: tuple[str, str, str],
        link_name: str = "",
    ) -> tuple[str, str, str]:
        """Append a case from the text around a PDF link

        :param header: text before the anchor: the posted date line (if any)
            and then the docket and case name line
        :param description: the anchor's text, ending in the decision date
        :param href: the PDF link
        :param previous: the docket, name and posted date of the previous
            decision in the same paragraph, used when a second link follows
            the first with no text of its own in between
        :param link_name: the case name, when the link holds it (the layout
            before August 2026) instead of the description
        :return: the docket, name and posted date of this decision
        """
        lines = [self._clean(line) for line in header.split("\n")]
        lines = [line for line in lines if line]

        posted_date = ""
        other_lines = []
        for line in lines:
            if posted := self.posted_re.match(line):
                posted_date = re.sub(r"\s+", "", posted.group("date"))
                # the docket and name can share the line with the date
                line = line[posted.end() :].strip()
            if line:
                other_lines.append(line)

        if not lines:
            # Another link in the same row: same case, same posted date
            docket, name, posted_date = previous
        else:
            # Stray text on a line of its own before the docket is not part
            # of the case
            for position, line in enumerate(other_lines):
                if self.docket_and_name_re.match(line):
                    other_lines = other_lines[position:]
                    break
            docket, name = self._split_docket_and_name(" ".join(other_lines))
            name = link_name or name

        description = self._clean(description)
        if not (docket and name):
            # An error, not a warning, so that the next layout change reaches
            # Sentry instead of going unnoticed again (#2509)
            logger.error(
                "superctguam: no %s for '%s'",
                "docket" if not docket else "case name",
                description,
            )

        # The decision date closes the description: "..., 12-17-2026". Dates
        # that do not exist, like 11-31-2026, must not reach the case
        row_date = (
            self._first_valid_date(
                re.findall(r"\d{1,2}-\d{1,2}-\d{4}", description)[::-1]
            )
            or self.find_date(description)
            or self._first_valid_date([posted_date])
        )
        if not row_date:
            logger.warning("superctguam: no date found for '%s'", name)

        self.cases.append(
            {
                "url": urljoin(self.url, href),
                "name": name,
                "docket": docket,
                "date": row_date or f"{self._year}/07/13",
                "date_filed_is_approximate": not row_date,
            }
        )
        return docket, name, posted_date

    @staticmethod
    def _first_valid_date(candidates: list[str]) -> str:
        """Return the first candidate that is a real date, or ''"""
        for candidate in candidates:
            try:
                parser.parse(candidate)
            except (ParserError, OverflowError, ValueError):
                continue
            return candidate
        return ""

    def _clean(self, text: str) -> str:
        """Normalize mojibake and runs of whitespace"""
        return re.sub(r"\s+", " ", self.mojibake_re.sub(" ", text)).strip()

    def _split_docket_and_name(self, text: str) -> tuple[str, str]:
        """Split "CF0514-19 & CF0563-20,   People v. Sarmiento" in two

        Case names can hold commas ("Ouano, and Estate of Ouano v. Paule")
        and so can the docket field in some old rows, so we match the docket
        pattern instead of cutting at the first comma.

        :param text: the docket and case name line
        :return: the docket and the case name; either may be empty
        """
        match = self.docket_and_name_re.match(text)
        if not match:
            # An unfamiliar docket format, like "1C0068197" or "CF-399-17":
            # take whatever short, digit-bearing text comes before the comma
            head, _, tail = text.partition(",")
            if (
                tail
                and re.fullmatch(r"[\w\- ]{3,30}", head)
                and re.search(r"\d", head)
                and not re.search(r"\bvs?\.", head)
            ):
                return head.strip(), tail.strip(" ,>")
            return "", text.strip(" ,>")

        docket = re.sub(
            r"\s*(?:-and-|&|\sand\s)\s*",
            " & ",
            match.group("docket"),
            flags=re.IGNORECASE,
        )
        return docket, match.group("name").strip(" ,>")

    def _process_legacy_html(self) -> None:
        """Process the legacy ``get_items`` API HTML, used for backscraping

        Legacy rows use a different layout than the current-year page: the
        docket sits in a bold ``<div>``, not ``span.CaseNumber``::

            <div>Posted: 12/23/2024</div>
            <div style="font-weight: bold;">CF0579-12</div>
            <h4><a href="...pdf">People v. Camacho</a></h4>
            <p>D&O Re ..., 12-16-2024</p>

        The docket is taken as-is from that bold div. The same formats listed
        in ``_process_html`` appear on legacy rows, including multi-docket
        values such as ``CF0011-21 & CF0586-20``.

        :return: None
        """
        middle_of_the_year = f"{self._year}/07/13"

        for item in self.html.xpath(
            '//div[contains(@class, "item_for_list")]'
        ):
            anchors = item.xpath(".//h4/a")
            if not anchors:
                logger.warning(
                    "superctguam: legacy row without PDF link, skipping"
                )
                continue

            anchor = anchors[0]
            name = anchor.text_content().strip()
            url = anchor.get("href")

            docket_divs = item.xpath(
                './/div[contains(@style, "font-weight: bold")]'
            )
            docket = docket_divs[0].text_content() if docket_divs else ""
            docket = self.mojibake_re.sub(" ", docket).strip()

            description = self.mojibake_re.sub(
                " ", " ".join(item.xpath(".//p//text()")).strip()
            )
            row_date = self.find_date(description)

            self.cases.append(
                {
                    "url": url,
                    "name": name,
                    "docket": docket,
                    "date": row_date or middle_of_the_year,
                    "date_filed_is_approximate": row_date is None,
                }
            )
