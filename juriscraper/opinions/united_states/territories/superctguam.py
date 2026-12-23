"""Scraper for Superior Court of Guam
CourtID: superctguam
Court Short Name: Superior Court of Guam
Author: Gianfranco Huaman
History:
  2026-06-24: Created by Gianfranco Huaman
"""

import re
from datetime import date
from urllib.parse import urljoin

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
    # A header line holding only docket number(s), with no case name
    docket_only_re = re.compile(
        r"^[A-Za-z0-9]{1,4}-?\d{2,7}(?:-\d{2,4})?"
        r"(?:\s*(?:,|&|\s)\s*[A-Za-z0-9]{1,4}-?\d{2,7}(?:-\d{2,4})?)*\s*,?$"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.status = "Unknown"

    def _parse_paragraph_lines(self, paragraph) -> list[dict]:
        """Split a ``<p>`` into ``<br>``-delimited logical lines."""
        lines: list[dict] = [{"before_anchor": "", "text": "", "anchor": None}]

        def append_text(chunk: str) -> None:
            if not chunk:
                return
            cur = lines[-1]
            cur["text"] += chunk
            if cur["anchor"] is None:
                cur["before_anchor"] += chunk

        def walk(node) -> None:
            if node.tag == "br":
                lines.append({"before_anchor": "", "text": "", "anchor": None})
                append_text(node.tail or "")
                return
            if (
                node.tag == "a"
                and ".pdf" in (node.get("href") or "").lower()
                and lines[-1]["anchor"] is None
            ):
                lines[-1]["anchor"] = node
                lines[-1]["text"] += node.text_content()
                append_text(node.tail or "")
                return
            append_text(node.text or "")
            for child in node:
                walk(child)
            append_text(node.tail or "")

        append_text(paragraph.text or "")
        for child in paragraph:
            walk(child)

        for line in lines:
            line["text"] = self.mojibake_re.sub(" ", line["text"]).strip()
            line["before_anchor"] = self.mojibake_re.sub(
                " ", line["before_anchor"]
            ).strip()
        return lines

    def _split_docket_and_name(self, text: str) -> tuple[str, str]:
        """Split ``'<docket>, <case name>'`` into ``(docket, name)``."""
        if "," in text:
            docket_part, name_part = text.split(",", 1)
            while "," in name_part and re.match(
                r"^\s*[A-Za-z]{1,3}-?\d{2,6}(?:-\d{2,4})?\s*$",
                name_part.split(",", 1)[0],
            ):
                extra, name_part = name_part.split(",", 1)
                docket_part = f"{docket_part}, {extra.strip()}"
            return docket_part.strip(" ,>\r\n"), name_part.strip(" ,\r\n")
        return "", text.strip(" ,\r\n")

    @override
    def _process_html(self) -> None:
        """Process the current-year decisions and orders page.

        Supports both the legacy layout (docket + anchor with case name on one
        line, followed by description/date on the next line) and the current
        layout (optional ``Posted:`` line, ``<docket>, <case name>`` line, and
        a PDF anchor whose text holds the description and date), including
        paragraphs that contain multiple decisions separated by ``<br><br>``.

        :return: None
        """
        paragraphs = self.html.xpath(
            '//div[contains(@class, "field--name-body")]'
            '//p[.//a[contains(@href, ".pdf")]]'
        )
        for paragraph in paragraphs:
            lines = self._parse_paragraph_lines(paragraph)
            posted_date = ""
            pending_header = ""

            for idx, line in enumerate(lines):
                text = line["text"]
                anchor = line["anchor"]

                if not text and anchor is None:
                    posted_date = ""
                    pending_header = ""
                    continue

                if anchor is None:
                    if text.lower().startswith("posted:"):
                        posted_date = text
                    elif not pending_header:
                        pending_header = text
                    continue

                url = urljoin(self.url, anchor.get("href"))
                anchor_text = self.mojibake_re.sub(
                    " ", anchor.text_content()
                ).strip(" ,\r\n")

                docket_only_header = bool(
                    pending_header
                    and self.docket_only_re.match(pending_header)
                )
                if line["before_anchor"] or docket_only_header:
                    # Old layout: "<docket>, <a href=...>Case Name</a><br>Desc, MM-DD-YYYY",
                    # with the docket either inline or on its own line above
                    docket = (line["before_anchor"] or pending_header).strip(
                        " ,>\r\n"
                    )
                    name = anchor_text
                    desc_parts = []
                    for nxt in lines[idx + 1 :]:
                        if nxt["anchor"] is not None or not nxt["text"]:
                            break
                        if nxt["text"].lower().startswith("posted:"):
                            break
                        desc_parts.append(nxt["text"])
                    description = " ".join(desc_parts).strip(" .,\r\n")
                else:
                    # New layout: "<docket>, <Case Name><br><a href=...>Desc, MM-DD-YYYY</a>"
                    docket, name = self._split_docket_and_name(pending_header)
                    if not name:
                        name = anchor_text
                    description = text

                if not docket or not name:
                    logger.error(
                        "superctguam: missing %s for row '%s'",
                        "docket" if not docket else "name",
                        url,
                    )

                row_date = self.find_date(description) or self.find_date(
                    posted_date
                )
                if not row_date:
                    logger.warning("superctguam: no date found for '%s'", name)

                self.cases.append(
                    {
                        "url": url,
                        "name": name,
                        "docket": docket,
                        "date": row_date or f"{self._year}/07/13",
                        "date_filed_is_approximate": row_date is None,
                    }
                )
                posted_date = ""
                pending_header = ""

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
