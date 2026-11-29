"""This site is pretty bad. Very little HTML; everything is separated by
<br> tags. There is currently a case at the bottom of the page from 2009
that has incomplete meta data. You can see it in the example document.

History:
 - 2026-11-29: backscraper over the Opinions Archive Search Form
"""

import json
import re
from datetime import date, datetime, timedelta

from typing_extensions import override

from juriscraper.AbstractSite import logger
from juriscraper.lib.string_utils import titlecase
from juriscraper.OpinionSite import ExtractedMetaData
from juriscraper.OpinionSiteLinear import OpinionSiteLinear


class Site(OpinionSiteLinear):
    # The Opinions Archive is a full text search over the opinion files; it
    # can't be queried by date. Every opinion has its filing date in the
    # caption, so the backscraper searches for that phrase and keeps the
    # files whose date in the index is that same day, or a few days before
    # for the files that were uploaded ahead of the filing. The results have
    # no case names; they are picked up from the document's text
    backscrape_url = "https://www2.ca3.uscourts.gov/indexsearch/query.aspx"
    # Older files are all dated 7/20/2014 or before in the index, which is
    # not their filing date. Some files up to June 2015 were also re-dated
    first_opinion_date = date(2014, 7, 21)
    days_interval = 7
    # a file prepared on a Friday may be filed on the next Monday
    max_days_before_filing = 3
    # 172893np.pdf, 172183p.pdf, 171710po.pdf
    file_regex = re.compile(r"^(\d{2})(\d{4})p")
    placeholder_name = "Placeholder case name"

    caption_regex = re.compile(
        r"""
        ^[ \t]*Nos?\.[ ].*\n            # No. 17-2893
        (?:.*\d{2}-\d{4}.*\n)*          # more docket numbers
        \s*(?:_+[ \t]*\n)?
        (?P<caption>(?:.*\n)+?)
        [ \t]*(?:_{3,}|On\s|Appeal\sfrom|Petition\sfor|\()
        """,
        re.X | re.M,
    )
    versus_regex = re.compile(r"^\s*v[.s]*\s*$", re.M | re.I)
    party_role_regex = re.compile(
        r"^\s*\W?(Appell|Cross-Appell|Petitioner|Respondent|Plaintiff"
        r"|Defendant|Debtor|Intervenor)",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.url = "http://www2.ca3.uscourts.gov/recentop/week/recprec.htm"
        self.court_id = self.__module__
        self.status = "Published"
        self.make_backscrape_iterable(kwargs)

    @override
    def _process_html(self) -> None:
        html = self.html
        if html is None:
            return

        for link in html.xpath('//a[contains(@href, "opinarch")]'):
            # "Filed 02/24/12, No. 10-4092"
            filed = link.xpath(
                "preceding-sibling::text()[starts-with("
                "translate(., 'FILED', 'filed'), 'filed')][1]"
            )[0].split(" ")
            lower_court = " ".join(
                link.xpath("following-sibling::text()[1]")
            ).strip()
            if not lower_court or lower_court.lower().startswith("filed"):
                lower_court = "Unknown"

            self.cases.append(
                {
                    "name": link.text_content(),
                    "url": link.get("href"),
                    "date": filed[1].strip().strip(","),
                    "docket": filed[3],
                    "lower_court": lower_court,
                }
            )

    @override
    async def _download_backwards(self, dates: tuple[date, date]) -> None:
        """Search the archive for each day of the range

        :param dates: (start, end) tuple, both inclusive
        :return: None
        """
        start, end = dates
        logger.info("Backscraping for range %s %s", start, end)

        self.url = self.backscrape_url

        # {download url: case}. A file may be in the results of more than
        # one day; the day that is the date of the file in the index wins
        same_day: dict[str, dict] = {}
        earlier: dict[str, dict] = {}

        for delta in range((end - start).days + 1):
            day = start + timedelta(days=delta)
            # Searching for "June 20, 2018"
            term = f"{day:%B} {day.day}, {day.year}"
            # Get a clean form for each search: the state of the page
            # keeps the page number of the previous results
            self.method = "GET"
            self.html = await self._download()
            target = "cmdExecuteSearch"
            while target:
                self._update_parameters(term, target)
                self.html = await self._download()
                target = self._process_backscrape_html(day, same_day, earlier)

        self.cases.extend({**earlier, **same_day}.values())
        self.method = "GET"

    def _update_parameters(self, term: str, target: str) -> None:
        """Build the body of the ASP.NET postback from the current page

        :param term: the search term
        :param target: the control that fires the postback: the search
            button or the pager's next page button
        :return: None
        """
        html = self.html
        if html is None:
            return

        self.method = "POST"
        self.parameters = {
            i.get("name"): i.get("value", "")
            for i in html.xpath("//input[@type='hidden'][@name]")
        }
        self.parameters.update(
            {
                "__EVENTTARGET": target,
                "rblSearchType": "Exact",
                "rtbUserSearchEntry": term,
                # the search box takes its value from here
                "rtbUserSearchEntry_ClientState": json.dumps(
                    {"validationText": term, "valueAsString": term}
                ),
            }
        )

    def _process_backscrape_html(
        self, day: date, same_day: dict[str, dict], earlier: dict[str, dict]
    ) -> str:
        """Parse a page of search results, keeping the files of `day`

        Opinions that cite the date are also in the results; the index
        date of each file is used to drop them

        :param day: the date being searched
        :param same_day: collects the files dated `day` in the index
        :param earlier: collects the files dated a few days before `day`
        :return: the name of the next page button, if there are more pages
        """
        html = self.html
        if html is None:
            return ""

        grid = "//table[@id='RadGridSearchResults_ctl00']"
        for row in html.xpath(f"{grid}/tbody/tr[td//a]"):
            file_name, _, _, modified = (
                cell.text_content().strip() for cell in row.xpath("td")[:4]
            )
            match = self.file_regex.search(file_name)
            # "6/20/2018"
            lag = (day - datetime.strptime(modified, "%m/%d/%Y").date()).days
            if not match or not 0 <= lag <= self.max_days_before_filing:
                continue

            # the links are http, which redirects
            url = row.xpath("td//a/@href")[0].replace("http://", "https://")
            (earlier if lag else same_day)[url] = {
                "name": self.placeholder_name,
                "url": url,
                "date": str(day),
                "docket": f"{match.group(1)}-{match.group(2)}",
            }

        # "21 items in 1 pages"
        pages = html.xpath(f"{grid}//div[contains(@class, 'rgInfoPart')]")
        current = html.xpath(f"{grid}//a[@class='rgCurrentPage']")
        if not pages or not current:
            return ""
        last_page = pages[0].xpath("strong/text()")[-1]
        if current[0].text_content().strip() == last_page:
            return ""
        return html.xpath(f"{grid}//input[@class='rgPageNext']/@name")[0]

    @override
    def extract_from_text(self, scraped_text: str) -> ExtractedMetaData:
        """Get the case name from the caption of the opinion

        The backscraper source has no case names

        :param scraped_text: the document's text
        :return: the case name, in the shape of Courtlistener's models
        """
        match = self.caption_regex.search(scraped_text[:5000])
        if not match:
            return {}

        sides = self.versus_regex.split(match.group("caption"), maxsplit=1)
        name = " v. ".join(filter(None, map(self.get_first_party, sides)))
        if not name:
            return {}
        return {
            "OpinionCluster": {"case_name": name},
            "Docket": {"case_name": name},
        }

    def get_first_party(self, side: str) -> str:
        """Get the first party of one of the sides of the caption

        :param side: the lines of the caption before or after the "v."
        :return: the name of the party
        """
        lines = []
        for line in side.strip("\n").split("\n"):
            # The parties are listed in the first paragraph, sometimes
            # followed by their role in the appeal
            if not line.strip() or self.party_role_regex.search(line):
                break
            lines.append(line.strip())

        party = " ".join(lines).split(";")[0]
        if party.split(" ")[0].isupper():
            # "JUDGE RICHARD P. HAAZ, Individually and in his Official..."
            party = re.split(r",\s+(?=[A-Za-z]?[a-z])", party)[0]
        return titlecase(party.strip(" ,*"))
