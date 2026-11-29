from datetime import date

from juriscraper.opinions.united_states.federal_appellate import ca11_p


class Site(ca11_p.Site):
    listing_url = "https://media.ca11.uscourts.gov/opinions/unpub/logname.php"
    first_opinion_date = date(2005, 1, 1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.status = "Unpublished"
