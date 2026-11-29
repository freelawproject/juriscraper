"""
History:
    - 2014-08-05: Updated by mlr because it was not working, however, in middle
      of update, site appeared to change. At first there were about five
      columns in the table and scraper was failing. Soon, there were seven and
      the scraper started working without my fixing it. Very odd.
    - 2023-01-13: Update to use RSS Feed
    - 2026-05-29: Updated URL after site moved feeds under /decisions/.
    - 2026-11-29: Added backscraper over the listing's JSON API.
"""

from datetime import date, timedelta

from juriscraper.opinions.united_states.federal_appellate import ca9_p


class Site(ca9_p.Site):
    backscrape_url = (
        "https://e2nz69peu7.execute-api.us-west-2.amazonaws.com/dev/memoranda"
    )
    backscrape_key = "memoranda"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.court_id = self.__module__
        self.url = "https://www.ca9.uscourts.gov/decisions/memoranda/index.xml"
        self.status = "Unpublished"
        # Unlike the opinions API, the memoranda API only lists the last 6
        # months, and replies with an HTTP 500 to cursors with older dates.
        # Older memoranda are only reachable through the keyword search of
        # the court's site, which can't be queried by date
        self.first_opinion_date = date.today() - timedelta(days=181)
        self.make_backscrape_iterable(kwargs)
