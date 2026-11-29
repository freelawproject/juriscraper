"""
Scraper for Alabama Supreme Court
CourtID: ala
Court Short Name: Alabama
Author: William Palin
Court Contact:
History:
 - 2023-01-04: Created.
 - 2023-11-14: Alabama no longer uses page or use selenium.
 - 2026-01-12: fetch detailed publication data from new API endpoint.
 - 2026-01-28: Add backscraper using pagination.
 - 2026-11-29: Add backscraper by date over the archived release lists.
"""

import re
import zlib
from datetime import date, datetime

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    court_str = "68f021c4-6a44-4735-9a76-5360b2e8af13"
    base_url = "https://publicportal-api.alappeals.gov"

    # The API has the release lists since May 12, 2023. The previous site
    # still lists the older ones as PDF files, each with a link per opinion
    archive_url = "https://judicial.alabama.gov/decision/supremecourtdecisions"
    archive_end_date = date(2023, 5, 11)
    release_date_regex = re.compile(r"[A-Z][a-z]+ \d{1,2}, \d{4}")
    opinion_link_regex = re.compile(
        rb"/URI\s*\((https?://[^)]*displaydocs[^)]*)\)"
    )
    # First page of the archived opinions
    text_release_regex = re.compile(
        r"^\s*REL:?\s*(\d{1,2}/\d{1,2}/\d{4})", re.I
    )
    text_caption_regex = re.compile(
        r"""
        ^[\s_]+\n\s*(?P<docket>\d{6,7}(\s+and\s+\d{6,7})*)\s*\n[\s_]+\n  # docket
        (?P<name>.+?)\n\s*                                               # caption
        (\(?Appeals?\s+from|PETITION|\(In\s+re|Certified\s+Question|\([A-Z]{2}-\d)
        """,
        re.X | re.S | re.M,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = f"{self.base_url}/courts/cms/publications"
        self.request["parameters"]["params"] = {
            "courtID": self.court_str,
            "page": 0,
            "size": 1,
            "sort": "publicationDate,desc",
        }
        self.make_backscrape_iterable(kwargs)

    async def _download(self, request_dict=None):
        """Download the publication list and then fetch detailed publication data.

        The initial API returns a list of publications, but we need to fetch
        the detailed publication endpoint to get full case information.
        """
        if self.test_mode_enabled():
            self.json = await super()._download(request_dict)
            return

        # First, get the list of publications
        resp = await super()._download(request_dict)

        # Get the publicationUUID from the initial response
        releases = resp["_embedded"]["results"]
        publication_uuid = releases[0].get("publicationUUID")

        # Fetch detailed publication data (no params needed for this endpoint)
        self.url = f"{self.base_url}/courts/{self.court_str}/cms/publication/{publication_uuid}"
        self.request["parameters"]["params"] = {}
        self.json = await super()._download(request_dict)

    @override
    def _process_html(self) -> None:
        date_filed = self.json["publicationDate"][:10]
        for publicationItem in self.json["publicationItems"]:
            if not publicationItem.get("documents", []):
                continue

            # Only process actual opinions, skip orders. The document name
            # has several forms. "Opinion", "Published Opinion" and
            # "Decision" are all in use, so match the word instead of the
            # exact string.
            if not re.search(
                r"\b(Opinion|Decision)\b",
                publicationItem["documents"][0]["documentName"],
            ):
                continue

            name = publicationItem["title"]

            url = "{}/courts/{}/cms/case/{}/docketentrydocuments/{}".format(
                self.base_url,
                self.court_str,
                publicationItem["caseInstanceUUID"],
                publicationItem["documents"][0]["documentLinkUUID"],
            )
            docket = publicationItem["caseNumber"]

            lower_court = ""
            lower_court_number = ""

            # Match (Appeal from <court>: <number>) format for standard appeals
            match = re.search(
                r"\(Appeal from (?P<lower_court>[^:]+):\s*(?P<lower_court_number>[^)]+)\)",
                name,
            )
            if match:
                lower_court = match.group("lower_court").strip()
                lower_court_number = match.group("lower_court_number").strip()
                name = name[: match.start()].rstrip()

            # For "In re:" cases, extract the actual case name from parenthetical
            in_re_match = re.search(r"\((In re: .*?)\)", name)
            if in_re_match:
                name = in_re_match.group(1).strip()

            judge = publicationItem["groupName"]
            if judge == "On Rehearing":
                judge = ""

            per_curiam = False
            if "curiam" in judge.lower():
                judge = ""
                per_curiam = True

            self.cases.append(
                {
                    "date": date_filed,
                    "name": name,
                    "docket": docket,
                    "status": "Published",
                    "url": url,
                    "judge": judge,
                    "per_curiam": per_curiam,
                    "lower_court": lower_court,
                    "lower_court_number": lower_court_number,
                }
            )

    async def _download_backwards(self, d: int | tuple[date, date]):
        """Fetches a page of publications for backscraping.

        :param d: a page of the API, or a (start, end) tuple of dates to
            look for in the archived release lists
        """
        if isinstance(d, tuple):
            await self._download_archive(*d)
            return

        self.url = f"{self.base_url}/courts/cms/publications"
        self.request["parameters"]["params"] = {
            "courtID": self.court_str,
            "page": d,
            "size": 1,
            "sort": "publicationDate,desc",
        }
        await self._download()
        self._process_html()

    @override
    def make_backscrape_iterable(self, kwargs: dict) -> None:
        """Checks if backscrape start and end arguments have been passed"""
        start = kwargs.get("backscrape_start")
        end = kwargs.get("backscrape_end")

        # Dates select the archived release lists; integers are API pages
        if start and end and "/" in str(start) and "/" in str(end):
            self.back_scrape_iterable = [
                (
                    datetime.strptime(start, "%Y/%m/%d").date(),
                    datetime.strptime(end, "%Y/%m/%d").date(),
                )
            ]
            return

        if start is None or not str(start).isdigit():
            start = 0
        if end is None or not str(end).isdigit():
            end = 100  # good amount of pages

        self.back_scrape_iterable = range(int(start), int(end))

    async def _download_archive(self, start: date, end: date) -> None:
        """Collect the opinions of the archived release lists in a range

        The release lists are PDF files, so the case name and the docket
        number are left for `extract_from_text`

        :param start: first release date to collect
        :param end: last release date to collect
        :return: None
        """
        logger.info("Backscraping archived releases from %s to %s", start, end)
        if end > self.archive_end_date:
            logger.warning(
                "Releases after %s are not in the archive; use page numbers",
                self.archive_end_date,
            )

        # the regular download is not used; don't let `parse` trigger it
        self.downloader_executed = True
        session = self.request["session"]
        response = await session.get(self.archive_url, follow_redirects=True)
        response.raise_for_status()
        tree = self._make_html_tree(response.text)

        for link in tree.xpath("//a[contains(@href, '_RL_')]"):
            match = self.release_date_regex.search(link.text_content())
            if not match:
                continue
            released = datetime.strptime(match.group(0), "%B %d, %Y").date()
            if not start <= released <= end:
                continue

            # the links still use http, which is redirected
            url = link.get("href").replace("http://", "https://")
            logger.info("Downloading release list %s", url)
            response = await session.get(url, follow_redirects=True)
            response.raise_for_status()

            for opinion_url in self.get_opinion_links(response.content):
                self.cases.append(
                    {
                        "date": released.strftime("%m/%d/%Y"),
                        "name": "Placeholder case name",
                        "docket": "Placeholder docket number",
                        "status": "Published",
                        "url": opinion_url,
                    }
                )

    def get_opinion_links(self, pdf: bytes) -> list[str]:
        """Get the links to the opinions from a release list PDF

        :param pdf: the content of the file
        :return: the links, in order and without repetitions
        """
        chunks = [pdf]
        for stream in re.finditer(rb"stream\r?\n(.*?)endstream", pdf, re.S):
            try:
                chunks.append(zlib.decompress(stream.group(1)))
            except zlib.error:
                continue

        links = []
        for chunk in chunks:
            for link in self.opinion_link_regex.findall(chunk):
                url = link.decode().replace("\\", "")
                if url not in links:
                    links.append(url)
        return links

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Get the case name and docket number of an archived opinion

        Only for opinions released before the API existed, which are
        collected by the backscraper without those values

        :param scraped_text: the opinion's text
        :return: the metadata
        """
        header = scraped_text[:3000]
        release = self.text_release_regex.search(header)
        if not release:
            return {}
        try:
            released = datetime.strptime(release.group(1), "%m/%d/%Y").date()
        except ValueError:
            return {}
        if released > self.archive_end_date:
            return {}

        match = self.text_caption_regex.search(header)
        if not match:
            return {}

        # consolidated cases repeat the docket and caption blocks; keep the
        # first caption and every docket number
        captions = re.split(r"_{5,}\s*(\d{6,7})\s*_{5,}", match.group("name"))
        name = " ".join(captions[0].split())
        dockets = [" ".join(match.group("docket").split()), *captions[1::2]]
        docket = ", ".join(dockets)
        return {
            "OpinionCluster": {"case_name": name},
            "Docket": {"case_name": name, "docket_number": docket},
        }
