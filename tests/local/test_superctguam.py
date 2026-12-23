from unittest import mock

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


LEGACY_DOCKET_ONLY_HTML = """
<div class="field--name-body">
  <p><span class="CaseNumber">CF0411-17</span><br>
  <a href="/sites/default/files/x.pdf">People v. Omagap</a><br>
  Decision and Order, 05-28-2026</p>
</div>
"""

MISSING_DOCKET_HTML = """
<div class="field--name-body">
  <p>Posted: 12/23/2026<br>
  <a href="/sites/default/files/y.pdf">D&amp;O Re Mootness, 12-23-2026</a></p>
</div>
"""


def _parse(raw):
    site = Site()
    site.url = site.base_url
    site.html = lxml_html.fromstring(raw)
    site.cases = []
    site._year = 2026
    site._process_html()
    return site.cases


def test_superctguam_legacy_docket_only_header():
    cases = _parse(LEGACY_DOCKET_ONLY_HTML)
    assert len(cases) == 1
    assert cases[0]["docket"] == "CF0411-17"
    assert cases[0]["name"] == "People v. Omagap"
    assert cases[0]["date"] == "05-28-2026"
    assert cases[0]["date_filed_is_approximate"] is False


def test_superctguam_logs_error_on_missing_docket():
    with mock.patch(
        "juriscraper.opinions.united_states.territories.superctguam.logger"
    ) as mock_logger:
        cases = _parse(MISSING_DOCKET_HTML)
    assert len(cases) == 1
    assert cases[0]["docket"] == ""
    mock_logger.error.assert_called_once()


def test_superctguam_no_error_for_complete_rows():
    with mock.patch(
        "juriscraper.opinions.united_states.territories.superctguam.logger"
    ) as mock_logger:
        _parse(NEW_LAYOUT_HTML)
    mock_logger.error.assert_not_called()
