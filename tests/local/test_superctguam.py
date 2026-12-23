from lxml import html as lxml_html

from juriscraper.opinions.united_states.territories.superctguam import Site

NEW_LAYOUT_HTML = """
<div class="field--name-body">
  <p>Posted: 12/23/2026<br>
  SP0004-26, &#160; Domen v. Guam Bd. of Nurse Exam'r<br>
  <a href="/sites/default/files/SuperiorDecisionsOrders/SP0004-26-12-23-2026.pdf">D&amp;O Re Mootness, 12-23-2026</a></p>

  <p><span class="postedDate">Posted: 8</span><span class="juryNote">/24/2026</span><br>
  CV0510-25, Korasan LLC v. Int'l Royal, Inc.<br>
  <a href="/sites/default/files/SuperiorDecisionsOrders/CV0510-25-08-24-2026.pdf">D&amp;O Den. Mot., 08-24-2026</a><br><br>
  <span class="postedDate">Posted: 8</span><span class="juryNote">/21/2026</span><br>
  CF0580-26, People v. Alberto<br>
  <a href="/sites/default/files/SuperiorDecisionsOrders/CF0580-26-08-21-2026.pdf">D&amp;O Bail Hr'g, 08-21-2026</a></p>

  <p><span class="CaseNumber">CV0644-24&gt;, Auayan v. Hilton Guam Resort and Spa</span><br>
  <a href="/sites/default/files/CV0644-24-07-23-2026.pdf">Decision and Order, 07-23-202</a>6</p>
</div>
"""


def test_superctguam_new_layout_and_multi_decision_paragraph():
    site = Site()
    site.url = site.base_url
    site.html = lxml_html.fromstring(NEW_LAYOUT_HTML)
    site.cases = []
    site._year = 2026
    site._process_html()

    assert len(site.cases) == 4
    assert site.cases[0] == {
        "url": "https://guamcourts.gov/sites/default/files/SuperiorDecisionsOrders/SP0004-26-12-23-2026.pdf",
        "name": "Domen v. Guam Bd. of Nurse Exam'r",
        "docket": "SP0004-26",
        "date": "12-23-2026",
        "date_filed_is_approximate": False,
    }
    assert site.cases[1]["docket"] == "CV0510-25"
    assert site.cases[1]["name"] == "Korasan LLC v. Int'l Royal, Inc."
    assert site.cases[1]["date"] == "08-24-2026"
    assert site.cases[2]["docket"] == "CF0580-26"
    assert site.cases[2]["name"] == "People v. Alberto"
    assert site.cases[2]["date"] == "08-21-2026"
    assert site.cases[3]["docket"] == "CV0644-24"
    assert site.cases[3]["name"] == "Auayan v. Hilton Guam Resort and Spa"
    assert site.cases[3]["date"] == "07-23-2026"
