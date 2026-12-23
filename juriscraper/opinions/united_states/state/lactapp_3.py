"""Scraper for the Louisiana Third Circuit Court of Appeal
CourtID: lactapp_3
Court Short Name: La. Ct. App. 3d Cir.
Author: grossir
History:
  2026-03-19: Created by grossir
  2026-03-24: Switched from calendar navigation to month/year search
  2026-11-29: Updated to the redesigned site, which broke the scraper
Notes:
  The site uses Cloudflare which blocks httpx via TLS fingerprinting.
  We use urllib.request which is not blocked.The site is an ASP.NET
  app. We search opinions by
  month and year using the site's search form.
"""

import re
import urllib.parse
from datetime import date, datetime
from urllib.parse import urljoin

from lxml import html as lxml_html
from typing_extensions import override

from juriscraper.lib.date_utils import unique_year_month
from juriscraper.lib.log_tools import make_default_logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSiteLinear import OpinionSiteLinear

logger = make_default_logger()


class Site(OpinionSiteLinear):
    base_url = "https://www.la3circuit.org"
    # oldest month with results on the search by month
    first_opinion_date = datetime(2003, 9, 1)
    days_interval = 28
    use_urllib = True
    form_prefix = "ctl00$MainPlaceHolder$"
    statuses = {"Published": "Published", "Non-published": "Unpublished"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = f"{self.base_url}/Cases/Opinions.aspx"
        self.status = "Unknown"
        self.needs_special_headers = True
        self.target_date = datetime.today()
        self.make_backscrape_iterable(kwargs)

    @staticmethod
    def _get_form_params(tree):
        """Extract form parameters from an ASP.NET page

        :param tree: lxml HTML tree
        :return: dict of form parameters
        """
        params = {}
        for inp in tree.xpath("//form//input[@name]"):
            name = inp.get("name", "")
            if name and "btn" not in name.lower():
                params[name] = inp.get("value", "")
        for sel in tree.xpath("//form//select[@name]"):
            if selected := sel.xpath(".//option[@selected]"):
                params[sel.get("name")] = selected[0].get(
                    "value", selected[0].text_content()
                )
            else:
                if first := sel.xpath(".//option"):
                    params[sel.get("name")] = first[0].get(
                        "value", first[0].text_content()
                    )
        return params

    async def _download(self, request_dict=None):
        """Override to perform the month/year search POST after initial load

        :param request_dict: optional request parameters
        :return: lxml HTML tree of search results
        """
        tree = await super()._download(request_dict)
        if self.test_mode_enabled():
            return tree

        target = self.target_date

        # "Advanced Search" by month
        params = self._get_form_params(tree)
        params["__EVENTTARGET"] = f"{self.form_prefix}btnOpinionSearch"
        params[f"{self.form_prefix}ddlSearchMonth"] = str(target.month)
        params[f"{self.form_prefix}ddlSearchYear"] = str(target.year)
        params[f"{self.form_prefix}hfUsedAdvancedSearch"] = "true"
        params[f"{self.form_prefix}hfActiveSearchMode"] = "Month"
        data = urllib.parse.urlencode(params).encode("utf-8")

        headers = dict(self.request["headers"])
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        headers["Accept-Encoding"] = "gzip, deflate"

        raw = self._urllib_fetch(self.url, data=data, headers=headers)

        return lxml_html.fromstring(raw.decode("utf-8"))

    @override
    def _process_html(self) -> None:
        tree = self.html
        if tree is None:
            return
        seen_urls = {case["url"] for case in self.cases}
        for row in tree.xpath("//article[contains(@class, 'opinion-row')]"):
            # label to value of the "Case Number", "Parish", "Trial Court"
            # and "Opinion Date" fields
            fields = {
                field.xpath("string(dt)").strip(): field.xpath(
                    "string(dd)"
                ).strip()
                for field in row.xpath(".//div[dt and dd]")
            }
            docket = re.sub(r"\s+", "", fields.get("Case Number", ""))

            link = row.xpath(".//a[contains(@href, 'Document.ashx')]/@href")
            if not link:
                logger.warning(
                    "No link found in row (docket: %s), skipping",
                    docket or "?",
                )
                continue
            url = urljoin(f"{self.base_url}/", link[0])

            name = re.sub(
                r"\s+",
                " ",
                row.xpath(
                    "string(.//div[contains(@class, 'opinion-description')])"
                ),
            ).strip()
            # Strip trailing ", ET AL." variations
            name = re.sub(r",?\s*ET\s+AL\.?\s*$", "", name, flags=re.I)
            # Ensure space after colons for proper titlecasing
            name = re.sub(r":(\S)", r": \1", name)
            name = titlecase(name)
            # Normalize "Versus" to "v."
            name = re.sub(r"\bVersus\b", "v.", name)

            parish = fields.get("Parish", "")
            lower_court = fields.get("Trial Court", "")
            # city courts are repeated as the parish
            if lower_court and parish and parish != lower_court:
                lower_court = f"{lower_court}, {parish} Parish"

            badge = row.xpath(
                "string(.//span[contains(@class, 'opinion-badge')])"
            ).strip()

            # Deduplicate by URL
            if url in seen_urls:
                logger.info(
                    "Skipping duplicate URL for docket %s: %s",
                    docket,
                    url,
                )
                continue
            seen_urls.add(url)

            self.cases.append(
                {
                    "name": name,
                    "docket": docket,
                    "date": fields.get("Opinion Date", ""),
                    "url": url,
                    "lower_court": lower_court,
                    "status": self.statuses.get(badge, self.status),
                }
            )

    async def _download_backwards(self, target_date: date) -> None:
        self.target_date = target_date
        self.html = await self._download()
        self._process_html()

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        super().make_backscrape_iterable(kwargs)
        self.back_scrape_iterable = unique_year_month(
            self.back_scrape_iterable
        )
