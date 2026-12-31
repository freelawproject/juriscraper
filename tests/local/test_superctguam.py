import unittest

from lxml import html as lxml_html

from juriscraper.opinions.united_states.territories.superctguam import Site

LINK = '<a href="/x/a.pdf">D&amp;O Re Mot., 12-17-2026</a>'


def parse(paragraphs: str) -> list[dict]:
    site = Site()
    site.url = site.base_url
    site.html = lxml_html.fromstring(
        f'<div class="field--name-body">{paragraphs}</div>'
    )
    site.cases = []
    site._year = 2026
    site._process_html()
    return site.cases


class SuperctguamRowsTest(unittest.TestCase):
    """Row layouts that the example page does not hold, but could"""

    def check(self, markup: str, docket: str, name: str) -> dict:
        cases = parse(markup)
        self.assertEqual(len(cases), 1, markup)
        self.assertEqual(
            (cases[0]["docket"], cases[0]["name"]), (docket, name), markup
        )
        return cases[0]

    def test_dockets_and_names(self):
        for docket_and_name, docket, name in [
            ("CV0380-26, Smith v. Jones", "CV0380-26", "Smith v. Jones"),
            ("cv0748-18, Smith v. Jones", "cv0748-18", "Smith v. Jones"),
            ("1C0068197, People v. X", "1C0068197", "People v. X"),
            ("CF-399-17, People v. X", "CF-399-17", "People v. X"),
            ("CV0380-2026, Smith v. Jones", "CV0380-2026", "Smith v. Jones"),
            (
                "CF0293-07, CF227-06, CF226-06, People v. Foo",
                "CF0293-07, CF227-06, CF226-06",
                "People v. Foo",
            ),
            (
                "CM0142-19-and-CF0427-19, People v. Inchin",
                "CM0142-19 & CF0427-19",
                "People v. Inchin",
            ),
            (
                "CF0514-19 and CF0563-20, People v. Sarmiento",
                "CF0514-19 & CF0563-20",
                "People v. Sarmiento",
            ),
            ("CV0380-26: Smith v. Jones", "CV0380-26", "Smith v. Jones"),
            (
                "CV0071-24, Ouano, and Estate of Ouano v. Paule",
                "CV0071-24",
                "Ouano, and Estate of Ouano v. Paule",
            ),
        ]:
            with self.subTest(docket_and_name=docket_and_name):
                self.check(f"<p>{docket_and_name}<br>{LINK}</p>", docket, name)

    def test_posted_line_variants(self):
        for posted in [
            "Posted: 12/18/2026",
            "posted: 12/18/2026",
            "Posted : 12 / 18 / 2026",
            "Posted: 12/18/26",
        ]:
            with self.subTest(posted=posted):
                case = self.check(
                    f"<p>{posted}<br>CV0380-26, Smith v. Jones<br>{LINK}</p>",
                    "CV0380-26",
                    "Smith v. Jones",
                )
                self.assertEqual(case["date"], "12-17-2026")

    def test_posted_date_is_the_fallback_date(self):
        link = '<a href="/x/a.pdf">Decision and Order</a>'
        cases = parse(
            f"<p>Posted: 12/18/2026<br>CV0380-26, A v. B<br>{link}</p>"
        )
        self.assertEqual(cases[0]["date"], "12/18/2026")

    def test_posted_line_sharing_a_line_with_the_docket(self):
        self.check(
            f"<p>Posted: 12/18/2026 CV0380-26, Smith v. Jones<br>{LINK}</p>",
            "CV0380-26",
            "Smith v. Jones",
        )

    def test_uppercase_pdf_extension(self):
        link = '<a href="/x/A.PDF">D&amp;O, 12-17-2026</a>'
        self.check(
            f"<p>CV0380-26, A v. B<br>{link}</p>", "CV0380-26", "A v. B"
        )

    def test_text_after_a_link_stays_out_of_the_next_header(self):
        cases = parse(
            f"<p>CV0380-26, A v. B<br>{LINK} (sealed)<br><br>"
            f"CV0381-26, C v. D<br>{LINK}</p>"
        )
        self.assertEqual(
            [(c["docket"], c["name"]) for c in cases],
            [("CV0380-26", "A v. B"), ("CV0381-26", "C v. D")],
        )

    def test_second_link_in_a_row_keeps_the_docket_and_name(self):
        second = '<a href="/x/b.pdf">Amended, 12-18-2026</a>'
        cases = parse(f"<p>CV0380-26, A v. B<br>{LINK} {second}</p>")
        self.assertEqual(
            [(c["docket"], c["name"], c["date"]) for c in cases],
            [
                ("CV0380-26", "A v. B", "12-17-2026"),
                ("CV0380-26", "A v. B", "12-18-2026"),
            ],
        )

    def test_last_digit_of_the_date_outside_the_link(self):
        link = '<a href="/x/a.pdf">D&amp;O Re Mot., 12-17-202</a>6'
        case = self.check(
            f"<p>CV0380-26, A v. B<br>{link}</p>", "CV0380-26", "A v. B"
        )
        self.assertEqual(case["date"], "12-17-2026")

    def test_impossible_date_does_not_reach_the_case(self):
        link = '<a href="/x/a.pdf">D&amp;O Re Mot., 11-31-2026</a>'
        site = Site()
        site.url = site.base_url
        site.html = lxml_html.fromstring(
            '<div class="field--name-body">'
            f"<p>Posted: 12/18/2026<br>CV0380-26, A v. B<br>{link}</p>"
            f"<p>Posted: 13/45/2026<br>CV0381-26, C v. D<br>{link}</p>"
            "</div>"
        )
        site.cases = []
        site._year = 2026
        site._process_html()
        self.assertEqual(
            [(c["date"], c["date_filed_is_approximate"]) for c in site.cases],
            [("12/18/2026", False), ("2026/07/13", True)],
        )
        # Would raise ParserError, and stop the whole scrape, on a bad date
        self.assertEqual(len(list(site._get_case_dates())), 2)

    def test_date_in_a_span_after_the_link(self):
        link = '<a href="/x/a.pdf">Decision and Order</a><span>, 12-17-2026</span>'
        case = self.check(
            f"<p>Posted: 12/18/2026<br>CV0380-26, A v. B<br>{link}</p>",
            "CV0380-26",
            "A v. B",
        )
        self.assertEqual(case["date"], "12-17-2026")

    def test_missing_docket_or_name_is_logged_as_an_error(self):
        for header in ["Posted: 12/18/2026", "CV0380-26", "Smith v. Jones"]:
            with self.subTest(header=header):
                with self.assertLogs(
                    "juriscraper.lib.log_tools", level="ERROR"
                ) as logs:
                    parse(f"<p>{header}<br>{LINK}</p>")
                self.assertIn("superctguam", logs.output[0])

    def test_second_link_keeps_the_posted_date_of_its_row(self):
        second = '<a href="/x/b.pdf">Amended Order</a>'
        cases = parse(
            f"<p>Posted: 12/18/2026<br>CV0380-26, A v. B<br>{LINK} {second}</p>"
        )
        self.assertEqual(cases[1]["date"], "12/18/2026")

    def test_new_posted_line_without_a_case_is_not_the_previous_case(self):
        cases = parse(
            f"<p>CV0380-26, A v. B<br>{LINK}<br><br>"
            f"Posted: 12/19/2026<br>{LINK}</p>"
        )
        self.assertEqual((cases[1]["docket"], cases[1]["name"]), ("", ""))

    def test_stray_line_before_the_docket(self):
        cases = parse(
            f"<p>CV0380-26, A v. B<br>{LINK}<br>(sealed)<br><br>"
            f"CV0381-26, C v. D<br>{LINK}</p>"
        )
        self.assertEqual(
            [(c["docket"], c["name"]) for c in cases],
            [("CV0380-26", "A v. B"), ("CV0381-26", "C v. D")],
        )

    def test_links_that_are_not_in_a_paragraph_are_reported(self):
        with self.assertLogs(
            "juriscraper.lib.log_tools", level="ERROR"
        ) as logs:
            cases = parse(f"<div>CV0380-26, A v. B<br>{LINK}</div>")
        self.assertEqual(cases, [])
        self.assertIn("PDF links", logs.output[0])

    def test_old_layout(self):
        cases = parse(
            '<p><span class="postedDate">Posted: </span>'
            '<span class="juryNote">6/25/2026</span><br>'
            '<span class="CaseNumber">CM0341-25</span>, '
            '<a href="/x/a.pdf">People v. Tapar</a><br>'
            "D&amp;O Den. Mot., 05-29-2026</p>"
        )
        self.assertEqual(
            [(c["docket"], c["name"], c["date"]) for c in cases],
            [("CM0341-25", "People v. Tapar", "05-29-2026")],
        )

    def test_posted_date_with_dashes(self):
        link = '<a href="/x/a.pdf">Decision and Order</a>'
        cases = parse(
            f"<p>Posted: 12-18-2026<br>CV0380-26, A v. B<br>{link}</p>"
        )
        self.assertEqual(
            (cases[0]["docket"], cases[0]["date"]), ("CV0380-26", "12-18-2026")
        )
