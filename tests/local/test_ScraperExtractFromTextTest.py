import logging
import unittest
from datetime import date, datetime

from juriscraper.lib.importer import build_module_list
from juriscraper.OpinionSite import OpinionSite


class ScraperExtractFromText(unittest.TestCase):
    """Adds specific tests to specific courts that are more-easily tested
    without a full integration test.
    """

    test_data = {
        "juriscraper.opinions.united_states.administrative_agency.bia": [
            (
                """Matter of Emmanuel LAGUERRE, Respondent \nDecided January 20, 2022 and more """,
                {
                    "OpinionCluster": {
                        "date_filed": "2022-01-20",
                        "date_filed_is_approximate": False,
                    }
                },
            ),
            (
                "Matter of Enrique ALDAY-DOMINGUEZ, Respondent\nDecided June 1, 2017",
                {
                    "OpinionCluster": {
                        "date_filed": "2017-06-01",
                        "date_filed_is_approximate": False,
                    }
                },
            ),
            (
                "Matter of O-A-R-G-, et al., Respondents\nDecided as amended April 16, 2025 1\n",
                {
                    "OpinionCluster": {
                        "date_filed": "2025-04-16",
                        "date_filed_is_approximate": False,
                    }
                },
            ),
            (
                "Matter of Leobardo DE JESUS-PLATON, Respondent\nDecided by Board January 17, 2025 1\n",
                {
                    "OpinionCluster": {
                        "date_filed": "2025-01-17",
                        "date_filed_is_approximate": False,
                    }
                },
            ),
            (
                "Matter of Foo, Respondent\nDecided by Attorney General April 30, 2025\n",
                {
                    "OpinionCluster": {
                        "date_filed": "2025-04-30",
                        "date_filed_is_approximate": False,
                    }
                },
            ),
            (
                "Matter of Bar, Respondent\nDecided by Acting Attorney General April 30, 2025\n",
                {
                    "OpinionCluster": {
                        "date_filed": "2025-04-30",
                        "date_filed_is_approximate": False,
                    }
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nm": [
            (
                "\n                                                                   Office of the         New Mexico\n                                                                       Director          Compilation\n                                                                                         Commission\n                                                            10:53:07 2025.08.04\n                                                                         '00'06-\n            IN THE SUPREME COURT OF THE STATE OF NEW MEXICO\n\nOpinion Number: 2025-NMSC-023\n\nFiling Date: April 21, 2025\n\nNo. S-1-SC-39283\n\nSTATE OF NEW MEXICO,\n\n      Plaintiff-Appellant,\n\nv.\n\nDEBORAH GREEN,\n\n      Defendant-Appellee.\n\nAPPEAL FROM THE DISTRICT COURT OF CIBOLA COUNTY\nJames Lawrence Sanchez, District Judge",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of Cibola County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "James Lawrence Sanchez"
                    },
                    "OpinionCluster": {"docket_number": "S-1-SC-39283"},
                },
            )
        ],
        "juriscraper.opinions.united_states.state.nmctapp": [
            (
                "\n                                                                   Office of the         New Mexico\n                                                                       Director          Compilation\n                                                                                         Commission\n                                                            10:53:07 2025.08.04\n                                                                         '00'06-\n            IN THE SUPREME COURT OF THE STATE OF NEW MEXICO\n\nOpinion Number: 2025-NMSC-023\n\nFiling Date: April 21, 2025\n\nNo. S-1-SC-39283\n\nSTATE OF NEW MEXICO,\n\n      Plaintiff-Appellant,\n\nv.\n\nDEBORAH GREEN,\n\n      Defendant-Appellee.\n\nAPPEAL FROM THE DISTRICT COURT OF CIBOLA COUNTY\nJames Lawrence Sanchez, District Judge",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of Cibola County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "James Lawrence Sanchez"
                    },
                    "OpinionCluster": {"docket_number": "S-1-SC-39283"},
                },
            )
        ],
        "juriscraper.opinions.united_states.state.ark": [
            (
                """HONORABLE JODI RAINES DENNIS,\nCite as 2022 Ark. 19\nSUPREME COURT OF ARKANSAS No. CV-21-173\n  ARKANSAS DEPARTMENT OF CORRECTION""",
                {"OpinionCluster": {"docket_number": "CV-21-173"}},
            ),
            # Some opinions don't have dockets because Arkansas publishes important announcements.
            (
                """Cite as 2022 Ark. 14\nSUPREME COURT OF ARKANSAS Opinion Delivered: January 27, 2022""",
                {},
            ),
        ],
        "juriscraper.opinions.united_states.state.arkctapp": [
            (
                """Cite as 2022 Ark. App. 51\nARKANSAS COURT OF APPEALS\nDIVISION II No. CV-20-579\n  ADDAM MAXWELL V.\nLORI MAXWELL""",
                {"OpinionCluster": {"docket_number": "CV-20-579"}},
            ),
            (
                """Cite as 2022 Ark. App. 43\nARKANSAS COURT OF APPEALS\nDIVISION IV No. E-21-215\n  FRED JACKSON""",
                {"OpinionCluster": {"docket_number": "E-21-215"}},
            ),
        ],
        "juriscraper.opinions.united_states.state.nyappterm_1st": [
            (
                """<br>PRESENT: Brigantti, J.P., Hagler, Tisch, JJ. \n\n <br>570410/22 \n<br> and more and more """,
                {"Docket": {"docket_number": "570410/22"}},
            ),
        ],
        "juriscraper.opinions.united_states.state.nyappterm_2nd": [
            (
                # https://www.courtlistener.com/opinion/10689722/xx/
                """Prando v Kelly</b></td>\n</tr>\n<tr>\n<td align=\"center\">2021 NY Slip Op 51241(U) [73 Misc 3d 144(A)]</td>\n</tr>\n<tr>\n<td align=\"center\">Decided on December 16, 2021</td>\n</tr>\n<tr>\n<td align=\"center\">Appellate Term, Second Department</td>\n</tr>\n<tr>\n<td align=\"center\">Published by New York State Law Reporting Bureau\npursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align=\"center\">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</tbody></table>\n<br><br>\n\nDecided on December 16, 2021\n<br><div>SUPREME COURT, APPELLATE TERM, SECOND\nDEPARTMENT, 9th and 10th JUDICIAL DISTRICTS</div>\n<br>PRESENT: : TERRY JANE RUDERMAN, P.J., ELIZABETH H. EMERSON, TIMOTHY\nS. DRISCOLL, JJ\n\n\n\n<br>2020-989 D C\n\n<br><br><div><b>Gregory Prando, App""",
                {"Docket": {"docket_number": "2020-989 D C"}},
            ),
        ],
        "juriscraper.opinions.united_states.state.sd": [
            (
                # https://www.courtlistener.com/opinion/9456271/mcgee-v-spencer-quarries-inc/pdf/
                """\n#29901-aff in pt & rev in pt-PJD & SRJ\n2023 S.D. 66\nIN THE SUPREME COURT\nOF THE\nSTATE OF SOUTH DAKOTA\n* * * *\nAUSTIN MCGEE, Plaintiff and Appellee,\nv.\nSPENCER QUARRIES, INC.,\na South Dakota Corporation, Defendant,\nand\nSOUTH DAKOTA DEPARTMENT OF\nTRANSPORTATION; KENT GATES,\nas an employee of the South Dakota\nDepartment of Transportation; and KRIS\nROYALTY, as an employee of the South\nDakota Department of Transportation, Defendants and Appellants.\n* * * *\nAPPEAL FROM THE CIRCUIT COURT OF\nTHE FIRST JUDICIAL CIRCUIT\nBRULE COUNTY, SOUTH DAKOTA\n* * * *\nTHE HONORABLE BRUCE V. ANDERSON\nJudge\n* * * *\n""",
                {
                    "Docket": {
                        "docket_number": "29901",
                        "appeal_from_str": "Circuit Court of the First Judicial Circuit Brule County",
                    },
                    "OpinionCluster": {
                        "disposition": "Affirmed in part and reversed in part",
                        "judges": "Patricia J. DeVaney, Steven R. Jensen",
                    },
                },
                """#30354-SRJ\n2024 S.D. 58\nIN THE SUPREME COURT\nOF THE""",
                {
                    "Docket": {"docket_number": "30354"},
                    "OpinionCluster": {"judges": "Steven R. Jensen"},
                },
                # https://www.courtlistener.com/opinion/9406747/estate-of-beadle/?q=court_id%3Asd&page=8
                """#30086, #30094-r-SPM\n2023 S.D. 26\nIN THE SUPREME COURT\nOF THE\nSTATE OF SOUTH DAKOTA""",
                {
                    "Docket": {"docket_number": "30086, 30094"},
                    "OpinionCluster": {
                        "judges": "Scott P. Myren",
                        "disposition": "Reversed and remanded",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.territories.nmariana": [
            (
                # 2022 MP 2: the e-filing stamp has the re-filing case number
                """CNMI SUPREME COURT\nFiling ID: 74026455\nCase No.: ADM-2024\nJudy Aldan\n\n                       Defendant-Appellant.\n\n              Supreme Court No. 2021-SCC-0007-CIV\n""",
                {
                    "Docket": {
                        "docket_number": "2021-SCC-0007-CIV",
                        "docket_number_raw": "Supreme Court No. 2021-SCC-0007-CIV",
                    }
                },
            ),
            (
                # 2016 MP 17: consolidated appeals
                """                Defendants-Appellees.\n\n  Supreme Court Nos. 2013-SCC-0006-CIV & 2013-SCC-0025-CIV\n                         (Consolidated)\n""",
                {
                    "Docket": {
                        "docket_number": "2013-SCC-0006-CIV & 2013-SCC-0025-CIV",
                        "docket_number_raw": "Supreme Court Nos. 2013-SCC-0006-CIV & 2013-SCC-0025-CIV",
                    }
                },
            ),
            (
                # 2005 MP 15: "Appeal" label, used in 2004-2007
                """                         Supreme Court Appeal Nos. 04-012-GA & 04-013-GA\n                                     Civil Action No. 97-0486\n""",
                {
                    "Docket": {
                        "docket_number": "04-012-GA & 04-013-GA",
                        "docket_number_raw": "Supreme Court Appeal Nos. 04-012-GA & 04-013-GA",
                    }
                },
            ),
            (
                # 2006 MP 22: "Consolidated" in the label
                """     Supreme Court Consolidated Appeal Nos. 04-0024-GA and 05-0006-GA\n                            Superior Court Civil Case No. 02-0037\n""",
                {
                    "Docket": {
                        "docket_number": "04-0024-GA and 05-0006-GA",
                        "docket_number_raw": "Supreme Court Consolidated Appeal Nos. 04-0024-GA and 05-0006-GA",
                    }
                },
            ),
            (
                # 1996 MP 20: older label in a pleading paper ")" column
                """COMMONWEALTH OF THE NORTHERN             )                       APPEAL NO. 95-006\nMARIANA ISLANDS,                         )                       CRIMINAL CASE NO. 94-136\n""",
                {
                    "Docket": {
                        "docket_number": "95-006",
                        "docket_number_raw": "Appeal No. 95-006",
                    }
                },
            ),
            (
                # 1996 MP 12
                """                                         Original Action No. 96-001\n""",
                {
                    "Docket": {
                        "docket_number": "96-001",
                        "docket_number_raw": "Original Action No. 96-001",
                    }
                },
            ),
            (
                # 2003 MP 8
                """                          CERTIFIED QUESTION NO. 02-001-OA\n""",
                {
                    "Docket": {
                        "docket_number": "02-001-OA",
                        "docket_number_raw": "Certified Question No. 02-001-OA",
                    }
                },
            ),
            (
                # A "Supreme Court No." label past `docket_text_limit` is a
                # citation in the opinion body, not the header
                " the judgment.\n" * 200
                + """     Supreme Court No. 2009-SCC-0031-GA\n""",
                {},
            ),
            (
                # 2009 MP 11: the next line's superior court number is left out
                """                     SUPREME COURT NO. 2009-SCC-0031-GA\n                         SUPERIOR COURT NO. 09-0066E\n""",
                {
                    "Docket": {
                        "docket_number": "2009-SCC-0031-GA",
                        "docket_number_raw": "Supreme Court No. 2009-SCC-0031-GA",
                    }
                },
            ),
            (
                # 2025 MP 10: starred in the listing, but per curiam
                """Case No.: 2024-SCC-0024-CQU\n            Supreme Court No. 2024-SCC-0024-CQU\n                         SLIP OPINION\nPER CURIAM:\n¶1      Defendant-Appellant""",
                {
                    "Docket": {
                        "docket_number": "2024-SCC-0024-CQU",
                        "docket_number_raw": "Supreme Court No. 2024-SCC-0024-CQU",
                    },
                    "Opinion": {"author_str": "", "per_curiam": True},
                },
            ),
            (
                # 3 N.M.I. 400: a "(per curiam)" citation isn't the heading
                """VILLAGOMEZ, Justice:\n     See Sablan v. Iginoef, 1 N.M.I. 190 (1990) (per curiam).""",
                {},
            ),
            (
                # 2005 MP 20: a PER CURIAM order appended after an authored
                # opinion, past `per_curiam_text_limit`
                """     Associate Justice Castro delivered the opinion of the Court.\n"""
                + " the judgment.\n" * 500
                + """     PER CURIAM:""",
                {},
            ),
        ],
        "juriscraper.opinions.united_states.federal_special.cavc": [
            (
                """           UNITED STATES COURT OF APPEALS FOR VETERANS CLAIMS\n\n                                             NO. 22-3306\n\n                               GEORGE D. PREWITT, JR., PETITIONER,\n\n                                                  V.\n\n                                     DENIS MCDONOUGH,\n                         SECRETARY OF VETERANS AFFAIRS, RESPONDENT.\n\n                       Before""",
                {
                    "OpinionCluster": {
                        "case_name": "George D. Prewitt, Jr. v. Denis McDonough"
                    }
                },
            ),
            (
                """          UNITED STATES COURT OF APPEALS FOR VETERANS CLAIMS\n\n                                            No. 17-1428\n\n                                  JESUS G. ATILANO, APPELLANT,\n\n                                                 V.\n\n                                    DENIS MCDONOUGH,\n                          SECRETARY OF VETERANS AFFAIRS, APPELLEE.\n\n               On Remand""",
                {
                    "OpinionCluster": {
                        "case_name": "Jesus G. Atilano v. Denis McDonough"
                    }
                },
            ),
            (
                """                UNITED STATES COURT OF APPEALS FOR VETERANS CLAIMS\n\nNO. 20-4372\n\nSHERRY CRAIG-DAVIDSON,                                                            APPELLANT,\n\n         V.\n\nDENIS MCDONOUGH,\nSECRETARY OF VETERANS AFFAIRS,                                                    APPELLEE.\n\n                      Before GREENBERG, MEREDITH, and LAURER, Judges.""",
                {
                    "OpinionCluster": {
                        "case_name": "Sherry Craig-Davidson v. Denis McDonough"
                    }
                },
            ),
        ],
        "juriscraper.opinions.united_states.federal_bankruptcy.bap1": [
            (
                """UNITED STATES BANKRUPTCY APPELLATE PANEL\n           FOR THE FIRST CIRCUIT\n                      _______________________________\n\n                            BAP No. MW 00-005\n                      _______________________________\n\n              IN RE: INDIAN MOTOCYCLE CO., INC. ,\n       INDIAN MOTOCYCLE APPAREL AND ACCESSORIES, INC.\n              INDIAN MOTOCYCLE MANUF CO., INC.,\n                              Debtors.\n                  _______________________________\n\n                      UNITED STATES OF AMERICA,\n                               Appellant,\n\n                                       v.\n\n        STERLING CONSULTING CORP., COLORADO RECEIVER\n          and STEVEN M. RODOLAKIS, CHAPTER 7 TRUSTEE,\n                             Appellees.\n                  _______________________________\n\n               Appeal from the United States Bankruptcy Court\n                 for the District of Massachusetts (Worcester)\n                (Hon. Henry J. Boroff, U.S. Bankruptcy Judge)\n\n                      _______________________________\n\n                             Before\n         GOODMAN, DE JESÚS, VAUGHN, U.S. Bankruptcy Judges\n                _______________________________\n\n  Peter Sklarew, U.S. Department of Justice, and Donald K. Stern, U.S. Attorney, on\n  brief for the Appellant.\n\n  Joseph H. Baldiga, Paul W. Carey of Mirick, O’Connell, DeMallie & Lougee and\n  Stephan M. Rodolakis, Mark S. Foss of Peters Massad & Rodolakis, on brief for the\n  Appellees.\n\n                      _______________________________\n\n                               April 26, 2001\n                      _______________________________\n\n""",
                {
                    "OpinionCluster": {"date_filed": date(2001, 4, 26)},
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nysupct_commercial": [
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_50461.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>Greason v Nahmad</h1>\n<p>2026 NY Slip Op 50461(U)</p>\n<p>April 3, 2026</p>\n<p>Supreme Court, New York County</p>\n<p>Joel M. Cohen, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Replevin—Stolen Chattel—Action to Recover Painting Seized during Nazi Era</div>\n<div>\n<p>Edward W. Greason, Plaintiff,</p>\n<p>v</p>\n<p>David Nahmad, INTERNATIONAL ART CENTER, S.A., Defendants.</p>\n</div>\n<p>Supreme Court, New York County</p>\n<p>Decided on April 3, 2026</p>\n<p>Index No. 650646/2014</p>\n<div>\n<p>Counsel for Plaintiff:</p>\n<p>PHILLIP C LANDRIGAN </p>\n<p>Landrigan &amp; Aurnou LLP </p>\n<p>235 Mamaroneck Avenue Suite 201, </p>\n<p>White Plains, NY 10605 </p>\n<p>Counsel for Defendants:</p>\n<p>Aaron Richard Golub </p>\n<p>Aaron Richard Golub, Esquire, P.C.</p>\n<p>42 E 64th Street </p>\n<p>New York, NY 10065</p>\n</div>\n<p>Joel M. Cohen, J.</p>\n",
                {
                    "Docket": {
                        "docket_number": "Index No. 650646/2014",
                        "case_name_full": "Edward W. Greason v. David Nahmad, INTERNATIONAL ART CENTER, S.A.",
                    },
                    "Opinion": {"author_str": "Joel M. Cohen"},
                    "OpinionCluster": {
                        "case_name_full": "Edward W. Greason v. David Nahmad, INTERNATIONAL ART CENTER, S.A."
                    },
                },
            ),
            (
                # https://nycourts.gov/reporter/3dseries/2023/2023_51345.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5">\n<tbody><tr>\n<td align="center"><b>1125 Morris Ave. Realty LLC v Title Issues Agency\nLLC</b></td>\n</tr>\n<tr>\n<td align="center">2023 NY Slip Op 51345(U) [81 Misc 3d 1215(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on December 12, 2023</td>\n</tr>\n<tr>\n<td align="center">Supreme Court, Bronx County</td>\n</tr>\n<tr>\n<td align="center">Gomez, J.</td>\n</tr>\n<tr>\n<td align="center"><font color="#FF0000">Published by <a href="https://www.courts.state.ny.us/reporter/">New York State Law Reporting\nBureau</a> pursuant to Judiciary Law § 431.</font></td>\n</tr>\n<tr>\n<td align="center"><font color="#FF0000">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</font></td></tr>\n</tbody></table><br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tbody><tr><td><br><div align="center"><b><font size="+1">1125 Morris\nAvenue Realty LLC, Plaintiff(s),\n\n<br><br>against<br><br>Title Issues Agency LLC, MARTIN E. KOFMAN,\nSTEVEN LOWENTHAL, ESQ., and LOWENTHAL PC, "JOHN DOE," "JANE DOE,"\n"ABC CORPORATION," AND "XYZ CORPORATION,"\nDefendant(s).</font></b></div><br><br>\n\n</td></tr></tbody></table><br><br>Index No. 809156/23E\n<br><br><br>\n<br>Counsel for plaintiff: Law Office of Jan V Farensbach<br><br>Counsel for\ndefendants: Rosenberg &amp; Steinmetz PC<br>\n<br>\n\n\n<br>Fidel E. Gomez, J.\n\n<p>In this action for, <i>inter alia</i>, breach of contract, defendants TITLE ISSUES""",
                {
                    "Docket": {
                        "docket_number": "Index No. 809156/23E",
                        "case_name_full": '1125 Morris Avenue Realty LLC, Plaintiff(s), against Title Issues Agency LLC, MARTIN E. KOFMAN, STEVEN LOWENTHAL, ESQ., and LOWENTHAL PC, "JOHN DOE," "JANE DOE," "ABC CORPORATION," AND "XYZ CORPORATION," Defendant(s).',
                    },
                    "Opinion": {"author_str": "Fidel E. Gomez"},
                    "Citation": "81 Misc 3d 1215(A)",
                    "OpinionCluster": {
                        "case_name_full": '1125 Morris Avenue Realty LLC, Plaintiff(s), against Title Issues Agency LLC, MARTIN E. KOFMAN, STEVEN LOWENTHAL, ESQ., and LOWENTHAL PC, "JOHN DOE," "JANE DOE," "ABC CORPORATION," AND "XYZ CORPORATION," Defendant(s).'
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nysupct": [
            (
                # https://www.nycourts.gov/reporter/pdfs/2025/2025_35880.pdf
                "FILED: DUTCHESS COUNTY CLERK 09/26/2025 04:08 PM   INDEX NO. 2023-50982\nNYSCEF DOC. NO. 80   RECEIVED NYSCEF: 09/25/2025\n",
                {"Docket": {"docket_number": "Index No. 2023-50982"}},
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2025/2025_35882.pdf
                "FILED: MONROE COUNTY CLERK 10/09/2025 10:11 AM   INDEX NO. E2020010270\nNYSCEF DOC. NO. 175   RECEIVED NYSCEF: 10/09/2025\n",
                {"Docket": {"docket_number": "Index No. E2020010270"}},
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2022/2022_35476.pdf
                # The "Index #:" county stamp and the NYSCEF stamp are mixed up.
                # First page, as extracted by CourtListener. See #2273
                "202204011046   Index #\n   INDEX     : E2019012159\n   NO.   E2019012159\nFILED:     MONROE COUNTY CLERK 04/01/2022 03:26 PM\nNYSCEF DOC. NO. 197   RECEIVED NYSCEF: 04/01/2022\n",
                {"Docket": {"docket_number": "Index No. E2019012159"}},
            ),
            (
                # Second page of the same PDF
                "202204011046   IndexNO.\n   INDEX  #: E2019012159\n   E2019012159\nFILED:     MONROE COUNTY CLERK 04/01/2022 03:26 PM\nNYSCEF DOC. NO. 197   RECEIVED NYSCEF: 04/01/2022\n",
                {"Docket": {"docket_number": "Index No. E2019012159"}},
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2023/2023_35538.pdf
                # Two NYSCEF stamps overlap and are mixed up
                "FILED: NASSAU COUNTY CLERK 12/22/2023 11:09 AM   INDEX NO.\n   INDEX     605773/2023\n   NO. 605773/2023\nNYSCEF DOC.\n   DOC. NO.\n   NO. 22   RECEIVED NYSCEF:\n   RECEIVED NYSCEF: 12/15/2023\n",
                {"Docket": {"docket_number": "Index No. 605773/2023"}},
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2023/2023_35769.pdf
                # OCR text, as extracted by CourtListener. See #2273
                "(FILED: NASSAU COUNTY CLERK 11/21/2023 10:28 AM INDEX NO.\n\nNYSCEF DOC. NO. 82 RECEIVED NYSCEF: 11/21/2023\n\nSUPREME COURT OF THE STATE OF NEW YORK\nCOUNTY OF NASSAU - CIVIL TERM PART 46\n\nPresent! HON. RHONDA E. FISCHER\nActing Justice of the Supreme Court\n\nAMY STRACK,\nPlaintiff, INDEX NO: 605580/2022\n-against-\n",
                {"Docket": {"docket_number": "Index No. 605580/2022"}},
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2018/2018_34617.pdf
                # OCR text, as extracted by CourtListener
                "(FILED: SUFFOLK COUNTY CLERK 02/¥472018°03:>20' Pn\n\nNYSCEF DOC.\nSHORT FORM ORDER\n\nNO. 24 RECEIVED NYSCEF: 02/14/2018\nINDEX NO.: 601403/2016\n\nSUPREME COURT - STATE OF NEW YORK\n",
                {"Docket": {"docket_number": "Index No. 601403/2016"}},
            ),
            (
                # A date right after an "INDEX" is not a docket number
                "FILED: MONROE COUNTY CLERK   INDEX\n   04/01/2022 03:26 PM\nNYSCEF DOC. NO. 197\n",
                {},
            ),
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_51324.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>MJ v MJ</h1>\n<p>2026 NY Slip Op 51324(U) [89 Misc 3d 1248(A)]</p>\n<p>August 18, 2026</p>\n<p>Supreme Court, Nassau County</p>\n<p>Edmund M. Dane, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Dismissal and Nonsuit—Failure to Appear—Deliberate Violation of Court Rules. Husband and Wife and Other Domestic Relationships—Counsel Fees—Party's Obstructionist Tactics</div>\n<div>\n<p>MJ, Plaintiff,</p>\n<p>v</p>\n<p>MJ, Defendant.</p>\n</div>\n<p>Supreme Court, Nassau County</p>\n<p>Decided on August 18, 2026</p>\n<p>Index No. XXXXXX/2020</p>\n<p>Edmund M. Dane, J.</p>\n",
                {
                    "Citation": "89 Misc 3d 1248(A)",
                    "Docket": {"case_name_full": "MJ v. MJ"},
                    "Opinion": {"author_str": "Edmund M. Dane"},
                    "OpinionCluster": {"case_name_full": "MJ v. MJ"},
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2019/2019_32654.pdf
                """Deboer v Friedman\n2019 NY Slip Op 32654(U)\nSeptember 4, 2019\nSupreme Court, New York County\nDocket Number: 654329/2018\nJudge: Arthur F. Engoron\n""",
                {
                    "Docket": {"docket_number": "654329/2018"},
                    "Opinion": {"author_str": "Arthur F. Engoron"},
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2019/2019_30152.pdf
                """1809 Emns Ave Inc. v American Signcrafters LLC\n2019 NY Slip Op 30152(U)\nJanuary 10, 2019\nSupreme Court, Kings County\nDocket Number: 517955/18\nJudge: Leon Ruchelsman\n""",
                {
                    "Docket": {"docket_number": "517955/18"},
                    "Opinion": {"author_str": "Leon Ruchelsman"},
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2021/2021_33275.pdf
                """Ciardiello v Village of New Paltz\n2021 NY Slip Op 33275(U)\nMarch 8, 2021\nSupreme Court, Ulster County\nDocket Number: Index No. EF18-3323\nJudge: Christopher E. Cahill\n""",
                {
                    "Docket": {"docket_number": "Index No. EF18-3323"},
                    "Opinion": {"author_str": "Christopher E. Cahill"},
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2018/2018_33709.pdf
                """Matter of Micklas v Town of Halfmoon Planning Bd.\n2018 NY Slip Op 33709(U)\nJanuary 10, 2018\nSupreme Court, Saratoga County\n Docket Number: 20171554\nJudge: Thomas D. Buchanan\nCases posted with a "30000""",
                {
                    "Docket": {"docket_number": "20171554"},
                    "Opinion": {"author_str": "Thomas D. Buchanan"},
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2023/2023_32445.pdf
                """Rothman v Puretz\n2023 NY Slip Op 32445(U)\nJuly 18, 2023\nSupreme Court, Monroe County\nDocket Number: Index No. E2023001856\nJudge: J. Scott Odorisi\nCases posted with a "30000" identifier, i""",
                {
                    "Docket": {"docket_number": "Index No. E2023001856"},
                    "Opinion": {"author_str": "J. Scott Odorisi"},
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2021/2021_30613.pdf
                """Dodaj v Lofti\n2021 NY Slip Op 30613(U)\nJanuary 13, 2021\nSupreme Court, Bronx County\nDocket Number: 20240/2019E\nJudge: Veronica G. Hummel\n""",
                {
                    "Docket": {"docket_number": "20240/2019E"},
                    "Opinion": {"author_str": "Veronica G. Hummel"},
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nycountyct": [
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_51543.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>People v J.A.</h1>\n<p>2026 NY Slip Op 51543(U)</p>\n<p>July 17, 2026</p>\n<p>County Court, Albany County</p>\n<p>Ricja Rice, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Infants—Juvenile Offenders—Removal to Family Court</div>\n<div>\n<p>The People of the State of New York,</p>\n<p>v</p>\n<p>J.A. (A Juvenile Offender), Juvenile Offender.</p>\n</div>\n<p>County Court, Albany County</p>\n<p>Decided on July 17, 2026</p>\n<p>FYC No. 70542-26/001</p>\n<div>\n<p>Nicholas Pittari, Esq., for the People</p>\n<p>Timothy Berry Esq., for the Juvenile Offender.</p>\n</div>\n<p>Ricja Rice, J.</p>\n",
                {
                    "Docket": {
                        "case_name_full": "The People of the State of "
                        "New York v. J.A. (A "
                        "Juvenile Offender), "
                        "Juvenile Offender.",
                        "docket_number": "FYC No. 70542-26/001",
                    },
                    "Opinion": {"author_str": "Ricja Rice"},
                    "OpinionCluster": {
                        "case_name_full": "The People of the "
                        "State of New York "
                        "v. J.A. (A Juvenile "
                        "Offender), Juvenile "
                        "Offender."
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2018/2018_33955.pdf
                """People v Wiltshire\n2018 NY Slip Op 33955(U)\nAugust 15, 2018\nCounty Court, Westchester County\nDocket Number: 18-0465-01\nJudge: Larry J. Schwartz\n""",
                {
                    "Docket": {"docket_number": "18-0465-01"},
                    "Opinion": {"author_str": "Larry J. Schwartz"},
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2020/2020_50084.htm  Docket number seems to be censored
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>People v J.S.</b></td>\n</tr>\n<tr>\n<td align="center">2020 NY Slip Op 50084(U) [66 Misc 3d 1213(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on January 17, 2020</td>\n</tr>\n<tr>\n<td align="center">County Court, Nassau County</td>\n</tr>\n<tr>\n<td align="center">Singer, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau\npursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on January 17, 2020\n<br><div align="center">County Court, Nassau County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>The People of the\nState of New York, Plaintiff,\n\n<br><br>against<br><br>J.S., Adolescent Offender.</b></div><br><br>\n\n</td></tr></table><br><br>FYC-00000-00\n<br><br>\n<br><br>N. Scott Banks, Attorney in Chief, Legal Aid Society of Nassau County, \n<br><br>Max Sullivan, Esq. \n<br><br>Hon. Madeline Singas, Nassau County District Attorney, \n<br><br>Christopher Mango, Esq. <p></p>\n\n\n<br>Conrad D. Singer, J.\n\n<br><br>The following paper""",
                {
                    "Docket": {
                        "docket_number": "FYC-00000-00",
                        "case_name_full": "The People of the State of New York, against J.S., Adolescent Offender.",
                    },
                    "Opinion": {"author_str": "Conrad D. Singer"},
                    "Citation": "66 Misc 3d 1213(A)",
                    "OpinionCluster": {
                        "case_name_full": "The People of the State of New York, against J.S., Adolescent Offender."
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nycivct": [
            (
                # https://www.nycourts.gov/reporter/pdfs/2026/2026_32217.pdf
                "CIVIL COURT OF THE CITY OF NEW YORK\nCOUNTY OF QUEENS: HOUSING PART D\n------------------------------------------------------------------x\nFEDERAL NATIONAL MORTGAGE ASSOCIATION,   Index No. LT-300363-26/QU\n",
                {"Docket": {"docket_number": "Index No. LT-300363-26/QU"}},
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2026/2026_32226.pdf
                "FILED: QUEENS CIVIL COURT - L&T 09/17/2026 03:55 INDEX\n   PM NO. LT-000568-26/QU [HO]\nNYSCEF DOC. NO. 37   RECEIVED NYSCEF: 09/17/2026\n",
                {"Docket": {"docket_number": "Index No. LT-000568-26/QU"}},
            ),
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_51343.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>State Farm Mut. Auto. Ins. Co. v Diallo</h1>\n<p>2026 NY Slip Op 51343(U) [89 Misc 3d 1250(A)]</p>\n<p>August 20, 2026</p>\n<p>Civil Court of the City of New York, Queens County</p>\n<p>Mark Kagan, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Employment Relationships—Respondeat Superior—Vicarious Liability—Independent Contract—Uber Driver</div>\n<div>\n<p>State Farm Mutual Automobile Insurance Company, As Subrogee of VICTOR GREENE, Plaintiff,</p>\n<p>v</p>\n<p>Amadou Oury Diallo A/K/A OURY DIALLO, AHMAD TURAY A/K/A SITTA TURAY, UBER USA LLC, RASIER NY LLC, RASIER CA LLC &amp; UBER TECHNOLOGIES INC., Defendants,</p>\n</div>\n<p>Civil Court of the City of New York, Queens County</p>\n<p>Decided on August 20, 2026</p>\n<p>Index No. CV-018973-24/QU</p>\n<div>\n<p>Plaintiff - </p>\n<p>Nicolini, Paradise, Ferretti &amp; Sabella </p>\n<p>114 Old Country Road, Suite 500</p>\n<p>Mineola, New York 11501 </p>\n<p>Tel (516) 741-6355</p>\n<p>Defendant —</p>\n<p>Baker, McEvoy &amp; Moskovits Firm</p>\n<p>5 Broadway, Suite 3</p>\n<p>Freeport, New York 11520 </p>\n<p>Tel (212) 857-8230 </p>\n<p>and</p>\n<p>Wilson Elser Moskowitz Edelson &amp; Dieker </p>\n<p>150 East 42 Street </p>\n<p>New York, New York 10017 </p>\n<p>Tel (212) 490-3000</p>\n</div>\n<p>Mark Kagan, J.</p>\n",
                {
                    "Citation": "89 Misc 3d 1250(A)",
                    "Docket": {
                        "docket_number": "Index No. CV-018973-24/QU",
                        "case_name_full": "State Farm Mutual Automobile Insurance Company, As Subrogee of VICTOR GREENE v. Amadou Oury Diallo A/K/A OURY DIALLO, AHMAD TURAY A/K/A SITTA TURAY, UBER USA LLC, RASIER NY LLC, RASIER CA LLC & UBER TECHNOLOGIES INC.",
                    },
                    "Opinion": {"author_str": "Mark Kagan"},
                    "OpinionCluster": {
                        "case_name_full": "State Farm Mutual Automobile Insurance Company, As Subrogee of VICTOR GREENE v. Amadou Oury Diallo A/K/A OURY DIALLO, AHMAD TURAY A/K/A SITTA TURAY, UBER USA LLC, RASIER NY LLC, RASIER CA LLC & UBER TECHNOLOGIES INC."
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2023/2023_23397.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>City of New York v "Doe"</b></td>\n</tr>\n<tr>\n<td align="center">2023 NY Slip Op 23397</td>\n</tr>\n<tr>\n<td align="center">Decided on December 18, 2023</td>\n</tr>\n<tr>\n<td align="center">Civil Court Of The City Of New York, Bronx County</td>\n</tr>\n<tr>\n<td align="center">Zellan, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and subject to revision before publication in the printed Official Reports.</td></tr>\n</table>\n<br><br>\nDecided on December 18, 2023\n<br><div align="center">Civil Court of the City of New York, Bronx County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>City \n\tof New York, Petitioner(s),\n\n<br><br>against<br><br>"John" "Doe" et al., Respondents.</b></div><br><br>\n\n</td></tr></table><br><br>Index No. LT-300755-22/BX\n<br><br><br>Maurice Dobson, Special Assistant Corporation Counsel, New York City Department of Housing Preservation &amp; Development (Isidore Scipio, of counsel), New York, NY, for petitioner.<br><br>April Whitehead, Irvington, NY, for respondents Alexander Aqel and Aqel Sheet Metal Inc.<p></p><br>Jeffrey S. Zellan, J. <p>Recitation, as required by CPLR 2219(a), of the papers considered in the review of this motion:</p>""",
                {
                    "Docket": {
                        "docket_number": "Index No. LT-300755-22/BX",
                        "case_name_full": 'City of New York, Petitioner(s), against "John" "Doe"',
                    },
                    "Opinion": {"author_str": "Jeffrey S. Zellan"},
                    "OpinionCluster": {
                        "case_name_full": 'City of New York, Petitioner(s), against "John" "Doe"'
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2023/2023_51315.htm
                """n<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>201 E. 164th St. Assoc., LLC v Calderon</b></td>\n</tr>\n<tr>\n<td align="center">2023 NY Slip Op 51315(U) [81 Misc 3d 1211(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on December 4, 2023</td>\n</tr>\n<tr>\n<td align="center">Civil Court Of The City Of New York, Bronx County</td>\n</tr>\n<tr>\n<td align="center">Ibrahim, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting\nBureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on December 4, 2023\n<br><div align="center">Civil Court of the City of New York, Bronx County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>201 East 164th\nStreet Associates, LLC, Petitioner,\n\n<br><br>against<br><br>Pastora Calderon &amp; ROSA IDALIA\nABDELNOUR, Respondents, \n     <br>"JOHN DOE" &amp; "JANE DOE" A/K/A DUNIA GOMEZ\nRespondents-Undertenants.</b></div><br><br>\n\n</td></tr></table><br><br>Index No. 11523/2020\n<br><br>\n<br>For Petitioner: Hertz, Cherson &amp; Rosenthal, PC<br><br>For Respondent:\nThe Bronx Defenders by Adam Markovics, Esq.<p></p>\n\n\nShorab Ibrahim, J.\n\n<p>Recitation, as required by C.P.L.R. § 2219(a), of the papers considered in\nreview of this motion.</p>""",
                {
                    "Docket": {
                        "docket_number": "Index No. 11523/2020",
                        "case_name_full": '201 East 164th Street Associates, LLC, against Pastora Calderon & ROSA IDALIA ABDELNOUR, "JOHN DOE" & "JANE DOE" A/K/A DUNIA GOMEZ Respondents-Undertenants.',
                    },
                    "Opinion": {"author_str": "Ibrahim"},
                    "OpinionCluster": {
                        "case_name_full": '201 East 164th Street Associates, LLC, against Pastora Calderon & ROSA IDALIA ABDELNOUR, "JOHN DOE" & "JANE DOE" A/K/A DUNIA GOMEZ Respondents-Undertenants.'
                    },
                    "Citation": "81 Misc 3d 1211(A)",
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nysurct": [
            (
                # https://www.nycourts.gov/reporter/pdfs/2026/2026_32204.pdf
                "   ENTERED\n   AUG 3 1 2026\nSURROGATE'S COURT OF THE STATE OF NEW YORK\nCOUNTY OF NEW YORK   DATA EN fRY DEPT\n   New YLvk C0 nt·; '.i.J• r ·,J:,to's Court\n------------------------------------------------------------------------x\nIn the Matter of the Petition for the Issuance of Letters of\nTrusteeship and Related Relief in the Estate of\n\n   EDULJI FRAMOZ DINSHAW,   DECISION and ORDER\n   File No.: 1970-1950/B\n",
                {"Docket": {"docket_number": "File No.: 1970-1950/B"}},
            ),
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_51243.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>Matter of McWilliams</h1>\n<p>2026 NY Slip Op 51243(U) [89 Misc 3d 1243(A)]</p>\n<p>August 10, 2026</p>\n<p>Surrogate's Court, Richmond County</p>\n<p>Matthew J. Titone, S.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Executors and Administrators—Appointment of Administrator—Objections to Appointment-Admissible Evidence Regarding Fitness</div>\n<div>\n<p>In the Matter of the Estate of Swithin McWilliams, a/k/a SWITHIN MCWILLIAMS, SR., Deceased.</p>\n</div>\n<p>Surrogate's Court, Richmond County</p>\n<p>Decided on August 10, 2026</p>\n<p>File No. 2024-1165</p>\n<p>Matthew J. Titone, S.</p>\n",
                {
                    "Citation": "89 Misc 3d 1243(A)",
                    "Docket": {
                        "docket_number": "File No. 2024-1165",
                        "case_name_full": "In the Matter of the Estate of Swithin McWilliams, a/k/a SWITHIN MCWILLIAMS, SR.",
                    },
                    "Opinion": {"author_str": "Matthew J. Titone"},
                    "OpinionCluster": {
                        "case_name_full": "In the Matter of the Estate of Swithin McWilliams, a/k/a SWITHIN MCWILLIAMS, SR."
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2023/2023_50144.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>Matter of Pia Jeong Yoon</b></td>\n</tr>\n<tr>\n<td align="center">2023 NY Slip Op 50144(U) [78 Misc 3d 1203(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on February 28, 2023</td>\n</tr>\n<tr>\n<td align="center">Surrogate\'s Court, Queens County</td>\n</tr>\n<tr>\n<td align="center">Kelly, S.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting\nBureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on February 28, 2023\n<br><div align="center">Surrogate\'s Court, Queens County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>Probate\nProceeding, Will of Pia Jeong Yoon, a/k/a PIA JEONG AE YOON, \n     <br>a/k/a PIA J. YOON, a/k/a JEONG YOON, a/k/a JEONG AE YOON,\nDeceased.\n</b></div><br><br>\n</td></tr></table><br><br>File No. 2021-31/C\n<br><br>\n<br>Petitioner\'s Attorney: J. John Kim. Esq<br><br>\n<br>Petitioner's Attorney: J. John Kim. Esq.<br>Pashman Stein Walder Hayden,\nPC<br>2900 Westchester Avenue, Suite 204, Purchase, New York 10577<br>(201)\n270-5470<br><br>Respondent's Attorney: Charlotte C. Lee, Esq.<br>277\nBroadway, Suite 400<br>New York, NY 10007<br>(212) 732-3366<p></p>\n\n\nPeter J. Kelly, S.\n\n<p>Petitioner moves for summary judgment in this proceeding which seeks leave to""",
                {
                    "Docket": {
                        "docket_number": "File No. 2021-31/C",
                        "case_name_full": "Probate Proceeding, Will of Pia Jeong Yoon, a/k/a PIA JEONG AE YOON, a/k/a PIA J. YOON, a/k/a JEONG YOON, a/k/a JEONG AE YOON",
                    },
                    "Opinion": {"author_str": "Kelly"},
                    "Citation": "78 Misc 3d 1203(A)",
                    "OpinionCluster": {
                        "case_name_full": "Probate Proceeding, Will of Pia Jeong Yoon, a/k/a PIA JEONG AE YOON, a/k/a PIA J. YOON, a/k/a JEONG YOON, a/k/a JEONG AE YOON"
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2020/2020_34495.pdf
                """Matter of Christopher J. A.\n2020 NY Slip Op 34495(U)\nMarch 16, 2020\nSurrogate\'s Court, Bronx County\nDocket Number: 81G1998/K\nJudge: Nelida Malave-Gonzalez\nCases posted with a "30000" identifier, i.e., 2013 NY Slip\nOp 30001(U)""",
                {
                    "Docket": {"docket_number": "81G1998/K"},
                    "Opinion": {"author_str": "Nelida Malave-Gonzalez"},
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nyfamct": [
            (
                # https://www.nycourts.gov/reporter/3dseries/2020/2020_50049.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>Matter of Robyn C. v William M.J.</b></td>\n</tr>\n<tr>\n<td align="center">2020 NY Slip Op 50049(U) [66 Misc 3d 1210(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on January 16, 2020</td>\n</tr>\n<tr>\n<td align="center">Family Court, Kings County</td>\n</tr>\n<tr>\n<td align="center">Vargas, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau\npursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on January 16, 2020\n<br><div align="center">Family Court, Kings County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>In the Matter of a\nProceeding Under Article 6 of the Family Court Act Robyn C., Petitioner,\n\n<br><br>against<br><br>William M. J. (Deceased) and EVA JANE P.,\nRespondent.</b></div><br><br>\n\n</td></tr></table><br><br>G-10994-19\n<br><br><br>The mother was represented by Elaine McKnight, Esq., 457 56th Street, Brooklyn,\nNY 11220, Tel. (917) 476-2900; Paramour was represented by Sharyn M. Duncan, Esq., 32\nCourt St., Suite 707, Brooklyn, NY 11201, sharynmdrushing@msn.com, Phone: (718)\n625-6777; and the Child is represented by Alyana Love, Esq, Children's Law Center.<p></p>\n\n\n<br>Javier E. Vargas, J.\n\n<br><br>Papers Numbered<br><br>Summons, Petition, Affidavit &amp; Exhibits Annexed\n1<br><br>Notice of Motion, Affirmation &amp; Exhibits Annexed 2<br><br>Notice of""",
                {
                    "Docket": {
                        "docket_number": "G-10994-19",
                        "case_name_full": "In the Matter of a Proceeding Under Article 6 of the Family Court Act Robyn C., against William M. J. (Deceased) and EVA JANE P.",
                    },
                    "Opinion": {"author_str": "Javier E. Vargas"},
                    "Citation": "66 Misc 3d 1210(A)",
                    "OpinionCluster": {
                        "case_name_full": "In the Matter of a Proceeding Under Article 6 of the Family Court Act Robyn C., against William M. J. (Deceased) and EVA JANE P."
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2022/2022_50020.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>Matter of Michelle B. v Thomas Y.</b></td>\n</tr>\n<tr>\n<td align="center">2022 NY Slip Op 50020(U) [73 Misc 3d 1238(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on January 11, 2022</td>\n</tr>\n<tr>\n<td align="center">Family Court, Kings County</td>\n</tr>\n<tr>\n<td align="center">Vargas, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau\npursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on January 11, 2022\n<br><div align="center">Family Court, Kings County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>In the Matter of a\nProceeding for Support Under Article 4 of the Family Court Act Michelle B., Petitioner,\n\n<br><br>against<br><br>Thomas Y., Respondent.</b></div><br><br>\n\n</td></tr></table><br><br>Docket No. F-30317/2004/19F\n<br><br><br>\n<br><br>The mother was represented by Rena C. Dawson, Esq., Karasayk &amp; Moschella,\nLLP, 233 Broadway, suite 2340, New York, NY 10006, Phone: (212) 233-3800,\nrdawson@kmattorneys.com ; the Father was unrepresented.<p></p>\n\n\n<br>Javier E. Vargas, J.\n""",
                {
                    "Docket": {
                        "docket_number": "Docket No. F-30317/2004/19F",
                        "case_name_full": "In the Matter of a Proceeding for Support Under Article 4 of the Family Court Act Michelle B., against Thomas Y.",
                    },
                    "Opinion": {"author_str": "Vargas"},
                    "Citation": "73 Misc 3d 1238(A)",
                    "OpinionCluster": {
                        "case_name_full": "In the Matter of a Proceeding for Support Under Article 4 of the Family Court Act Michelle B., against Thomas Y."
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nycrimct": [
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_51511.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>People v Miller</h1>\n<p>2026 NY Slip Op 51511(U)</p>\n<p>July 17, 2026</p>\n<p>Criminal Court of the City of New York, Kings County</p>\n<p>Juan D. Abreu, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Crimes—Disclosure—Certificate of Compliance—Due Diligence</div>\n<div>\n<p>People of the State of New York, X</p>\n<p>v</p>\n<p>Fabian Miller, Defendant.</p>\n</div>\n<p>Criminal Court of the City of New York, Kings County</p>\n<p>Decided on July 17, 2026</p>\n<p>Docket No. CR-060169-25KN</p>\n<div>\n<p>For the People: Sofia Rocher, Assistant District Attorney, Office of the Kings County District Attorney</p>\n<p>For the Defendant: Jordan Payne, Attorney at Law, The Legal Aid Society</p>\n</div>\n<p>Juan D. Abreu, J.</p>\n",
                {
                    "Docket": {
                        "case_name_full": "People of the State of New "
                        "York v. Fabian Miller",
                        "docket_number": "Docket No. CR-060169-25KN",
                    },
                    "Opinion": {"author_str": "Juan D. Abreu"},
                    "OpinionCluster": {
                        "case_name_full": "People of the State "
                        "of New York v. "
                        "Fabian Miller"
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_51274.shtml with the docket changed to a bare number
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>People v Vega</h1>\n<p>2026 NY Slip Op 51274(U) [89 Misc 3d 1246(A)]</p>\n<p>August 14, 2026</p>\n<p>Criminal Court of the City of New York, New York County</p>\n<p>Ilona B. Coleman, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Crimes—Disclosure—Automatic Discovery-Good Faith and Due Diligence</div>\n<div>\n<p>The People of the State of New York, Plaintiff,</p>\n<p>v</p>\n<p>Orlando Vega, Defendant.</p>\n</div>\n<p>Criminal Court of the City of New York, New York County</p>\n<p>Decided on August 14, 2026</p>\n<p>2017KN054132</p>\n<div>\n<p>Alvin L. Bragg, Jr., District Attorney, New York County (Hannah Hicks of counsel), for plaintiff. </p>\n<p>Twyla Carter, The Legal Aid Society, New York City (Tracey Tae, of counsel), for defendant.</p>\n</div>\n<p>Ilona B. Coleman, J.</p>\n",
                {
                    "Citation": "89 Misc 3d 1246(A)",
                    "Docket": {
                        "docket_number": "2017KN054132",
                        "case_name_full": "The People of the State of New York v. Orlando Vega",
                    },
                    "Opinion": {"author_str": "Ilona B. Coleman"},
                    "OpinionCluster": {
                        "case_name_full": "The People of the State of New York v. Orlando Vega"
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_51274.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>People v Vega</h1>\n<p>2026 NY Slip Op 51274(U) [89 Misc 3d 1246(A)]</p>\n<p>August 14, 2026</p>\n<p>Criminal Court of the City of New York, New York County</p>\n<p>Ilona B. Coleman, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Crimes—Disclosure—Automatic Discovery-Good Faith and Due Diligence</div>\n<div>\n<p>The People of the State of New York, Plaintiff,</p>\n<p>v</p>\n<p>Orlando Vega, Defendant.</p>\n</div>\n<p>Criminal Court of the City of New York, New York County</p>\n<p>Decided on August 14, 2026</p>\n<p>CR-004361-26NY</p>\n<div>\n<p>Alvin L. Bragg, Jr., District Attorney, New York County (Hannah Hicks of counsel), for plaintiff. </p>\n<p>Twyla Carter, The Legal Aid Society, New York City (Tracey Tae, of counsel), for defendant.</p>\n</div>\n<p>Ilona B. Coleman, J.</p>\n",
                {
                    "Citation": "89 Misc 3d 1246(A)",
                    "Docket": {
                        "docket_number": "CR-004361-26NY",
                        "case_name_full": "The People of the State of New York v. Orlando Vega",
                    },
                    "Opinion": {"author_str": "Ilona B. Coleman"},
                    "OpinionCluster": {
                        "case_name_full": "The People of the State of New York v. Orlando Vega"
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2018/2018_50128.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>People v Hot</b></td>\n</tr>\n<tr>\n<td align="center">2018 NY Slip Op 50128(U) [58 Misc 3d 1215(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on January 18, 2018</td>\n</tr>\n<tr>\n<td align="center">Criminal Court Of The City Of New York, Kings County</td>\n</tr>\n<tr>\n<td align="center">Leo, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau\npursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on January 18, 2018\n<br><div align="center">Criminal Court of the City of New York, Kings County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>The People of the\nState of New York\n\n<br><br>against<br><br>Amela Hot, Defendant.</b></div><br><br>\n\n</td></tr></table><br><br>2017KN054132\n<br><br><br>Labe M. Richman, 305 Broadway, Suite 100, New York, New York, 10007, attorney\nfor defendant Amela Hot<br><br>Eric Gonzalez, District Attorney, Kings County, by Sapna\nKishnani Esq., Assistant District Attorney, Brooklyn, of Counsel for the People<p></p>\n\n\n<br>Donald Leo, J.\n""",
                {
                    "Docket": {
                        "docket_number": "2017KN054132",
                        "case_name_full": "The People of the State of New York against Amela Hot",
                    },
                    "Opinion": {"author_str": "Leo"},
                    "Citation": "58 Misc 3d 1215(A)",
                    "OpinionCluster": {
                        "case_name_full": "The People of the State of New York against Amela Hot"
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2018/2018_50503.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>People v Smith</b></td>\n</tr>\n<tr>\n<td align="center">2018 NY Slip Op 50503(U) [59 Misc 3d 1211(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on March 16, 2018</td>\n</tr>\n<tr>\n<td align="center">Criminal Court Of The City Of New York, Queens County</td>\n</tr>\n<tr>\n<td align="center">Drysdale, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau\npursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on March 16, 2018\n<br><div align="center">Criminal Court of the City of New York, Queens County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>The People of the\nState of New York, Plaintiff,\n\n<br><br>against<br><br>James Smith, Defendant.</b></div><br><br>\n\n</td></tr></table><br><br>CR-024874-17QN\n<br><br>\n<br><br>ADA Mattew Powers, ADA Kevin Timpone &amp; ADA Latoya Cryder, for the\nPeople<br><br>Virginia A. Conroy, Esq., for the Defendant<p></p>\n\n\n<br>Althea E. Drysdale, J.\n\n<p>The defendant, James Smith, is charged with driving while intoxicated (VTL §""",
                {
                    "Docket": {
                        "docket_number": "CR-024874-17QN",
                        "case_name_full": "The People of the State of New York, against James Smith",
                    },
                    "Opinion": {"author_str": "Althea E. Drysdale"},
                    "Citation": "59 Misc 3d 1211(A)",
                    "OpinionCluster": {
                        "case_name_full": "The People of the State of New York, against James Smith"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nyclaimsct": [
            (
                # https://www.nycourts.gov/reporter/pdfs/2023/2023_35460.pdf
                "FILED: NYS COURT OF CLAIMS 10/02/2023 11:16 AM   CLAIM NO. 136668\n",
                {"Docket": {"docket_number": "Claim No. 136668"}},
            ),
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_50648.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>Jones v State of New York</h1>\n<p>2026 NY Slip Op 50648(U)</p>\n<p>April 14, 2026</p>\n<p>Court of Claims</p>\n<p>Zainab A. Chaudhry, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>Labor—Safe Place to Work—Road Construction Accident</div>\n<div>\n<p>Charles Jones, Claimant,</p>\n<p>v</p>\n<p>The State of New York,<sup>FN1</sup> Defendant.</p>\n</div>\n<p>Court of Claims</p>\n<p>Decided on April 14, 2026</p>\n<p>Claim No. 138592</p>\n<div>\n<p>For Claimant:</p>\n<p>HACH &amp; ROSE, LLP</p>\n<p>By: George W. Ilchert, Esq. </p>\n<p>For Defendant:</p>\n<p>ONDROVIC &amp; PLATEK, PLLC</p>\n<p>By: Daniel E. O'Neill, Esq.</p>\n</div>\n<p>Zainab A. Chaudhry, J.</p>\n",
                {
                    "Docket": {
                        "case_name_full": "Charles Jones v. The State "
                        "of New York",
                        "docket_number": "Claim No. 138592",
                    },
                    "Opinion": {"author_str": "Zainab A. Chaudhry"},
                    "OpinionCluster": {
                        "case_name_full": "Charles Jones v. "
                        "The State of New "
                        "York"
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2026/2026_51095.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>Bishop v State of New York</h1>\n<p>2026 NY Slip Op 51095(U) [89 Misc 3d 1228(A)]</p>\n<p>July 10, 2026</p>\n<p>Court of Claims</p>\n<p>Linda K. Mejias-Glover, J.</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>This opinion is uncorrected and will not be published in the printed Official Reports.</p>\n</div>\n<div><b>Digest-Index Classification: </b>State—Claim against State—Permission to File Late Claim—Court of Claims Act Substantive Pleading Requirements</div>\n<div>\n<p>Lance R. Bishop, Sr, Claimant,</p>\n<p>v</p>\n<p>State of New York, Defendant.</p>\n</div>\n<p>Court of Claims</p>\n<p>Decided on July 10, 2026</p>\n<p>Claim No. NONE</p>\n<div>\n<p>For Claimant:</p>\n<p>LANCE R. BISHOP, SR, Pro Se</p>\n<p>For Defendant:</p>\n<p>HON. LETITIA JAMES, NYS ATTORNEY GENERAL</p>\n<p>By: Noah T. Seabrook, Esq.</p>\n</div>\n<p>Linda K. Mejias-Glover, J.</p>\n",
                {
                    "Citation": "89 Misc 3d 1228(A)",
                    "Docket": {
                        "case_name_full": "Lance R. Bishop, Sr v. State of New York"
                    },
                    "Opinion": {"author_str": "Linda K. Mejias-Glover"},
                    "OpinionCluster": {
                        "case_name_full": "Lance R. Bishop, Sr v. State of New York"
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/pdfs/2018/2018_34469.pdf
                """Lawrence v State of N.Y. Dept. of\nCommunity Supervision\n2018 NY Slip Op 34469(U)\nJanuary 10, 2018\nCourt of Claims\nDocket Number: Index No. 2010-038-505\nJudge: W. Brooks DeBow\n""",
                {
                    "Docket": {"docket_number": "Index No. 2010-038-505"},
                    "Opinion": {"author_str": "W. Brooks DeBow"},
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2023/2023_50204.htm
                """<div>\n\nMartinaj v State of New York (2023 NY Slip Op 50204(U))\n<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>Martinaj v State of New York</b></td>\n</tr>\n<tr>\n<td align="center">2023 NY Slip Op 50204(U) [78 Misc 3d 1211(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on March 2, 2023</td>\n</tr>\n<tr>\n<td align="center">Court Of Claims</td>\n</tr>\n<tr>\n<td align="center">Vargas, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting\nBureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on March 2, 2023\n<br><div align="center">Court of Claims</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>Bernardo\nMartinaj, Claimant,\n\n<br><br>against<br><br>State of New York, Defendant.</b></div><br><br>\n\n</td></tr></table><br><br>Claim No. 136323-A\n<br><br><br>\n<br>For Claimant:<br>Bernardo Martinaj, Pro se<br><br>For Defendant:<br>Hon. Letitia James, Attorney General of the State of New York<br>By: Douglas R.\nKemp, Esq. Assistant Attorney General<p></p>\n\n\nJavier E. Vargas, J.\n\n<p>This Court having presided over the instant trial on February 7, 2023, heard the""",
                {
                    "Docket": {
                        "docket_number": "Claim No. 136323-A",
                        "case_name_full": "Bernardo Martinaj, against State of New York",
                    },
                    "Opinion": {"author_str": "Vargas"},
                    "OpinionCluster": {
                        "case_name_full": "Bernardo Martinaj, against State of New York"
                    },
                    "Citation": "78 Misc 3d 1211(A)",
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nydistct": [
            (
                # https://www.nycourts.gov/reporter/current/3dseries/2025/2025_25307.shtml
                "<!DOCTYPE html><html><body><div>\n<div>\n<h1>Krinsky-Say Venture, LLC v Matt Guiliano's Play Like A Pro LLC</h1>\n<p>2025 NY Slip Op 25307 [89 Misc3d 915]</p>\n<p>May 13, 2025</p>\n<p>Paul L. Damato, J.</p>\n<p>District Court of Suffolk County, Fourth District</p>\n<p>Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</p>\n<p>As corrected through Wednesday, September 16, 2026</p>\n</div>\n<div>\n<p>Krinsky-Say Venture, LLC, Petitioner,</p>\n<p>v</p>\n<p>Matt Guiliano's Play Like A Pro LLC, Doing Business as Open State Works and Another, et al., Respondents.</p>\n</div>\n<p>District Court of Suffolk County, Fourth District, May 13, 2025</p>\n<div>\n",
                {
                    "Citation": "89 Misc3d 915",
                    "Docket": {
                        "case_name_full": "Krinsky-Say Venture, LLC v. "
                        "Matt Guiliano's Play Like A "
                        "Pro LLC, Doing Business as "
                        "Open State Works and "
                        "Another"
                    },
                    "Opinion": {"author_str": "Paul L. Damato"},
                    "OpinionCluster": {
                        "case_name_full": "Krinsky-Say "
                        "Venture, LLC v. "
                        "Matt Guiliano's "
                        "Play Like A Pro "
                        "LLC, Doing Business "
                        "as Open State Works "
                        "and Another"
                    },
                },
            ),
            (
                # https://nycourts.gov/reporter/3dseries/2023/2023_51308.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>Sims v Regis</b></td>\n</tr>\n<tr>\n<td align="center">2023 NY Slip Op 51308(U) [81 Misc 3d 1210(A)]</td>\n</tr>\n<tr>\n<td align="center">Decided on November 30, 2023</td>\n</tr>\n<tr>\n<td align="center">District Court Of Nassau County, Second District</td>\n</tr>\n<tr>\n<td align="center">Montesano, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting\nBureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be\npublished in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on November 30, 2023\n<br><div align="center">District Court of Nassau County, Second District</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>Alistair Sims,\nClaimant,\n\n<br><br>against<br><br>Lance Frantz Regis A/K/A LANCE REGIS A/K/A\nLANCE F. REGIS A/K/A FRANTZ L. REGISTRE A/K/A REGISTRE FRANTZ\nA/K/A VANCE REGIS A/K/A REGIS LANCE A/K/A REGIS L. FRANTZ,\nDefendant(s).</b></div><br><br>\n\n</td></tr></table><br><br>Index No. SC-000830-23/NA \n<br><br>\n<br>Alistair Sims; Lance Regis<br>\n\n\n<br>Michael A. Montesano, J.\n\n<p class="auto-style1">Papers Considered:</p>""",
                {
                    "Docket": {
                        "docket_number": "Index No. SC-000830-23/NA",
                        "case_name_full": "Alistair Sims, against Lance Frantz Regis A/K/A LANCE REGIS A/K/A LANCE F. REGIS A/K/A FRANTZ L. REGISTRE A/K/A REGISTRE FRANTZ A/K/A VANCE REGIS A/K/A REGIS LANCE A/K/A REGIS L. FRANTZ, Defendant(s).",
                    },
                    "Opinion": {"author_str": "Michael A. Montesano"},
                    "Citation": "81 Misc 3d 1210(A)",
                    "OpinionCluster": {
                        "case_name_full": "Alistair Sims, against Lance Frantz Regis A/K/A LANCE REGIS A/K/A LANCE F. REGIS A/K/A FRANTZ L. REGISTRE A/K/A REGISTRE FRANTZ A/K/A VANCE REGIS A/K/A REGIS LANCE A/K/A REGIS L. FRANTZ, Defendant(s)."
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nyjustct": [
            (
                # https://nycourts.gov/reporter/3dseries/2023/2023_51421.htm
                """<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>People v Brennan</b></td>\n</tr>\n<tr>\n<td align="center">2023 NY Slip Op 51421(U)</td>\n</tr>\n<tr>\n<td align="center">Decided on December 22, 2023</td>\n</tr>\n<tr>\n<td align="center">Justice Court Of The Village Of Piermont, Rockland County</td>\n</tr>\n<tr>\n<td align="center">Ruby, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and will not be published in the printed Official Reports.</td></tr>\n</table>\n<br><br>\n\nDecided on December 22, 2023\n<br><div align="center">Justice Court of the Village of Piermont, Rockland County</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>People of the State of New York, Plaintiff,\n\n<br><br>against<br><br>Matthew Brennan, Defendant.</b></div><br><br>\n\n</td></tr></table><br><br>Case No. 23-050020\n<br><br>\n<br><br>For the People:Denise L. Weiss, Esq., Deputy Town Attorney, Town of Clarkstown \n<br><br>For the Defendant:Matthew Brennan, pro se<p></p>\n\n\n<br>Marc R. Ruby, J.\n\n<p class="auto-style1">RELEVANT FACTS AND PROCEDURAL HISTORY</p>\n<p>This action was tra""",
                {
                    "Docket": {
                        "docket_number": "Case No. 23-050020",
                        "case_name_full": "People of the State of New York, against Matthew Brennan",
                    },
                    "Opinion": {"author_str": "Marc R. Ruby"},
                    "OpinionCluster": {
                        "case_name_full": "People of the State of New York, against Matthew Brennan"
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.nycityct": [
            (
                # https://nycourts.gov/reporter/3dseries/2023/2023_23374.htm
                """<div>\n\nPotentia Mgt. Group, LLC v D.W. (2023 NY Slip Op 23374)\n\n\n\n\n[*1]\n<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>Potentia Mgt. Group, LLC v D.W.</b></td>\n</tr>\n<tr>\n<td align="center">2023 NY Slip Op 23374</td>\n</tr>\n<tr>\n<td align="center">Decided on December 1, 2023</td>\n</tr>\n<tr>\n<td align="center">Utica City Court</td>\n</tr>\n<tr>\n<td align="center">Giruzzi, J.</td>\n</tr>\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and subject to revision before publication in the printed Official Reports.</td></tr>\n</table>\n<br><br>\nDecided on December 1, 2023\n<br><div align="center">Utica City Court</div>\n\n<br><table width="75%" border="1" cellspacing="1" cellpadding="4" align="center"><tr><td><br><div align="center"><b>Potentia Management Group, LLC\n\n<br><br>against<br><br>D.W.</b></div><br><br>\n\n</td></tr></table><br><br>Docket No. CV-00357-23\n<br><br>Ralph W. Fusco, Esq., for the Plaintiff<br><br>Benjamin M. Burdick, Esq., for the Defendant<p></p>\n\n\n<br>F. Christopher Giruzzi, J.\n\n<p class="auto-style1">Procedural History</p>\n<i>a. Initial Filings</i><p>On February 10, 2023, Potentia Management Group, LLC, (hereinafter referred to as Potentia Management and / o""",
                {
                    "Docket": {
                        "docket_number": "Docket No. CV-00357-23",
                        "case_name_full": "Potentia Management Group, LLC against D.W.",
                    },
                    "Opinion": {"author_str": "F. Christopher Giruzzi"},
                    "OpinionCluster": {
                        "case_name_full": "Potentia Management Group, LLC against D.W."
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nd": [
            (
                # Case without paragraph numbers
                # https://www.courtlistener.com/api/rest/v3/opinions/10473075/
                """IN THE SUPREME COURT\n                  STATE OF NORTH DAKOTA\n\n                                2024 ND 143\n\nRonald Wayne Wootan,                                 Petitioner and Appellant\n      v.\nState of North Dakota,                              Respondent and Appellee\n\n                                No. 20240025\n\nAppeal from the District Court of Rolette County, Northeast Judicial District,\nthe Honorable Anthony S. Benson, Judge.\n\nAFFIRMED.\n\nPer Curiam.\n\nKiara C. Kraus-Parr, Grand Forks, ND, for petitioner and appellant.\n\nBrian D. Grosinger, State’s Attorney, Rolla, ND, for respondent and appellee.\n\f                               Wootan v. State\n                                No. 20240025\n\nPer Curiam.\n\n      Ronald Wootan appeals from an order denying his postconviction relief\napplication entered after the district court held an evidentiary hearing on\nremand. See Wootan v. State,""",
                {
                    "Citation": "2024 ND 143",
                },
            ),
            (
                # Example of a consolidated case
                # https://www.courtlistener.com/api/rest/v3/opinions/10473085/
                """IN THE SUPREME COURT\n                        STATE OF NORTH DAKOTA\n\n                                      2024 ND 141\n\nRenae Irene Gerszewski,                                           Petitioner and Appellee\n      v.\nConrad Keith Rostvet,                                          Respondent and Appellant\n\n\n\n                                     No. 20230361\n\n\n\nConrad Keith Rostvet,                                            Petitioner and Appellant\n      v.\nRenae Irene Gerszewski,                                         Respondent and Appellee\n\n\n\n                                     No. 20230362\n\n\n\nConrad Rostvet,                                                  Petitioner and Appellant\n      v.\nWayne Gerszewski,                                               Respondent and Appellee\n\n\n\n                                     No. 20230363\n\n\n\nAppeal from the District Court of Walsh County, Northeast Judicial District, the Honorable\nBarbara L. Whelan, Judge.\n\fAFFIRMED.\n\nOpinion of the Court by Tufte, Justice.\n\nSamuel A. Gereszek, Grand Forks, N.D., for appellees.\n\nTimothy C. Lamb, Grand Forks, N.D., for appellant.\n\f                                 Gerszewski v. Rostvet\n                                Nos. 20230361–20230363\n\nTufte, Justice.\n\n[¶1] Conrad Rostvet appeals from a district court’s order""",
                {
                    "Citation": "2024 ND 141",
                    "OpinionCluster": {"case_name": "Gerszewski v. Rostvet"},
                    "Docket": {
                        "case_name": "Gerszewski v. Rostvet",
                        "docket_number": "Nos. 20230361-20230363",
                        "appeal_from_str": "District Court of Walsh County, Northeast Judicial District",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Barbara L. Whelan"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.wis": [
            (
                # https://www.wicourts.gov/sc/opinion/DisplayDocument.pdf?content=pdf&seqNo=669658
                """2023 WI 50\nS C W\nUPREME OURT OF ISCONSIN\nCASE NO.: 2021AP938-CR\nCOMPLETE TITLE: State of Wisconsin,""",
                {
                    "Citation": "2023 WI 50",
                },
            )
        ],
        "juriscraper.opinions.united_states.state.wisctapp": [
            (
                # https://www.wicourts.gov/ca/opinion/DisplayDocument.pdf?content=pdf&seqNo=799325
                """2024 WI App 36\nCOURT OF APPEALS OF WISCONSIN\nPUBLISHED OPINION""",
                {
                    "Citation": "2024 WI App 36",
                },
            )
        ],
        "juriscraper.opinions.united_states.state.conn": [
            # Example with Syllabus https://www.courtlistener.com/opinion/9505807/markley-v-state-elections-enforcement-commission/
            (
                """   2                                     ,0                          0 Conn. 1\n                    Markley v. State Elections Enforcement Commission\n\n\n              JOE MARKLEY ET AL. v. STATE ELECTIONS\n                   ENFORCEMENT COMMISSION\n                           (SC 20726)\n             Robinson, C. J., and McDonald, Mullins, Ecker and Alexander, Js.\n\n                                            Syllabus\n\n         The plaintiffs, M and S, candidates for state legislative offices in the 2014\n            general election, appealed to the trial court from the decision of the\n            defendant, the State Elections Enforcement Commission, which\n            assessed fines against the plaintiffs upon determining that they had\n            violated certain state statutes and regulations governing campaign\n            financing and the Citizens’ Election Program (program) (§ 9-700 et seq.).\n            The plaintiffs’ respective campaign committees had each applied for\n            and received public funding grants through the program. During the 2014\n            election cycle, the plaintiffs’ campaign committees published certain\n            communications and advertisements that made various references to\n            the record and policies of D, then the governor, who was running for\n            reelection at that time. The communications both touted the plaintiffs’\n            respective accomplishments and positions and referred to their opposi-\n            tion to the agenda advanced by D and D’s Democratic allies, including\n            tax hikes and increased spending. One of the communications high-\n            lighted votes taken by S’s opponent in the 2014 election, C, when C\n            was serving as a state representative. C filed a complaint with the\n            commission, alleging that the communications were impermissible cam-\n            paign expenditures under the program. C relied on an advisory opinion\n            previously issued by the commission, in which it interpreted the statutes\n            (§§ 9-601b and 9-607 (g)) defining the term ‘‘expenditure’’ and governing\n            the permissibility of campaign expenditures, as well as the state regula-\n            tions (§§ 9-706-1 and 9-706-2) implementing the program, and concluded\n            that, in the absence of a statutory exception to the definition of ‘‘expendi-\n            ture,’’ funds in a candidate committee’s account may not be used to\n            make a communication that is not directly related to the candidate’s\n            own electoral race and that also promotes the defeat of or attacks a\n            candidate who is not a direct opponent of the candidate sponsoring the\n            communication but who is running in a different race. After a hearing,\n            the commission found that the plaintiffs had violated the applicable\n            statutes and regulations by using their candidate committee funds to\n            pay for communications that criticized D in the course of promoting\n            their opposition to D’s policies. On appeal to the trial court, the plaintiffs\n            claimed that the statutes and regulations imposing expenditure limita-\n            tions as a condition of receiving public funding violated their rights\n            under the first amendment to the United States constitution by restricting\n            their ability to speak about other, nonopposing candidates. The trial\n            court agreed with the commission’s conclusion that the plaintiffs had\n\x0c0, 0                         CONNECTICUT LAW JOURNAL                                       Page 1\n\n\n\n\n       0 Conn. 1                             ,0                                       3\n                  Markley v. State Elections Enforcement Commission\n           violated the applicable statutes and regulations, insofar as the communi-\n           cations constituted the functional equivalent of express advocacy for\n           the defeat of D in his reelection bid, and the trial court further concluded\n           that the program constituted a valid, alternative route by which the\n           plaintiffs voluntarily had elected to exercise their first amendment rights\n           and that the program’s conditions did not abridge those rights. Accord-\n           ingly, the trial court rendered judgment upholding the commission’s\n           decision, from which the plaintiffs appealed. On appeal, the plaintiffs\n           claimed, inter alia, that the commission’s enforcement of the applicable\n           statutes and regulations to preclude publicly funded candidates from\n           using their candidate committee funds to pay for campaign communica-\n           tions, which, as a rhetorical device, invoke the name of a candidate in\n           a different electoral race to refer more broadly to the policies or political\n           party associated with that candidate, violated their first amendment\n           rights.\n\n       Held that the commission’s enforcement of the applicable statutes and\n          regulations in accordance with its advisory opinion imposed an unconsti-\n          tutional condition in violation of the first amendment to the extent that\n          it penalized the plaintiffs for mentioning D’s name in a manner that was\n          not the functional equivalent of speech squarely directed at D’s reelection\n          campaign, and, accordingly, this court reversed the trial court’s judgment\n          and remanded the case with direction to sustain the plaintiffs’ adminis-\n          trative appeal:\n\n          Following an examination of the United States Supreme Court’s decisions\n          considering the constitutionality of various campaign finance reform\n          laws under the first amendment and a discussion of the unconstitutional\n          conditions doctrine, pursuant to which the government may not deny a\n          benefit to a person on a basis that infringes his or her constitutionally\n          protected freedom of speech, even if that person is not otherwise entitled\n          to such a benefit, this court observed that, although laws that burden\n          political speech, including expenditure limitations, ordinarily are subject\n          to strict scrutiny, candidates who voluntarily accept public campaign\n          funding also accept reasonable terms and conditions attendant to such\n          programs that otherwise may abridge their free speech rights.\n\n          Nevertheless, the fact that a candidate voluntarily participates in a gov-\n          ernment program is not dispositive of the first amendment issue, when, as\n          in the present case, the program restrictions at issue are not generalized\n          expenditure limits but, rather, directly govern the specific content of\n          a publicly financed candidate’s communications, and, because public\n          campaign financing laws that restrict political expression operate to\n          burden a candidate’s core first amendment speech, the court must look\n          beyond voluntariness and apply strict scrutiny to determine whether the\n          restrictions are narrowly tailored to achieve the traditional goals of public\n          campaign financing, namely, promoting participation in the campaign\n          financing program, reducing fundraising burdens and the corrupting\n\x0cPage 2                          CONNECTICUT LAW JOURNAL                                       0, 0\n\n\n\n\n         4                                      ,0                          0 Conn. 1\n                     Markley v. State Elections Enforcement Commission\n             effects of contributions and the pursuit of contributions on government\n             decision making, facilitating candidate communications with the elector-\n             ate, and protecting the fiscal integrity of the program.\n\n             Prohibiting publicly funded candidates from engaging in campaign\n             speech concerning other electoral races survives strict scrutiny if it is\n             narrowly tailored to protect the public fisc by enforcing the limitations\n             of the program, and limitations on campaign speech that refer to a\n             candidate in another race are narrowly tailored to achieve that compel-\n             ling state interest only when the speech at issue is unquestionably the\n             functional equivalent of express advocacy or campaign speech concern-\n             ing the candidate involved in the other race, rather than a rhetorical\n             device intended to communicate where the speaker stands on the issues.\n\n             Moreover, this court recognized that candidates must be able to commu-\n             nicate where they stand on issues in relation to other candidates and\n             public officials, and invoking prominent political figures by name will\n             sometimes provide the most meaningful and effective way for a candidate\n             to explain to voters their political ideals, policy commitments, and the\n             values they hope to bring to the office they seek, even if some of those\n             political figures may happen to be candidates elsewhere on the ballot\n             in a particular election, and the rhetorical value of being able to categorize\n             oneself in relation to other political candidates is especially great in\n             state legislative races.\n\n             Nonetheless, the commission could apply the standard articulated in its\n             advisory opinion to preclude publicly funded candidates from using\n             committee funds to promote the defeat of or to attack a candidate who\n             is not a direct opponent of the candidate sponsoring the communication\n             but who is engaged in a different electoral race, as that standard was\n             not, on its face, an unconstitutional condition in violation of the first\n             amendment, to the extent that it ensured that public funds are spent\n             only on qualifying campaigns without exceeding the amount of the grant\n             allotted per race, but, if that standard is applied in a way that muzzles\n             a publicly funded candidate’s political speech beyond that necessary to\n             prevent the funding of campaign speech with respect to a clearly identi-\n             fied candidate running in a different electoral race, it is a content based\n             restriction that is an unconstitutional condition in violation of the\n             first amendment.\n\n             In determining whether campaign communications by a publicly funded\n             candidate who uses the name of a candidate engaged in a different\n             electoral race as a rhetorical device to refer to a set of policies opposed\n             or supported by the publicly funded candidate constitutes impermissible\n             electoral communications, rather than a constitutionally protected mes-\n             sage in direct furtherance of the publicly funded candidate’s own cam-\n             paign for office, this court relied on the opinion announcing the judgment\n             of the United States Supreme Court in Federal Election Commission v.\n\x0c0, 0                        CONNECTICUT LAW JOURNAL                                      Page 3\n\n\n\n\n       0 Conn. 1                           ,0                                       5\n                Markley v. State Elections Enforcement Commission\n         Wisconsin Right to Life, Inc. (551 U.S. 449), which held that a court\n         should find that a campaign communication is the functional equivalent\n         of express advocacy of election or defeat of a candidate, rather than\n         permissible discussion of issues and candidates who are intimately tied\n         to public issues, only if the communication is susceptible of no reasonable\n         interpretation other than as an appeal to vote for or against a specific can-\n         didate.\n\n         Furthermore, the functional equivalent of express advocacy standard is\n         objective and focuses on the substance of the communication rather\n         than on its effect or considerations of the speaker’s intent to affect the\n         election, and, although the distinction between permissible discussion\n         of issues and candidates, on the one hand, and prohibited advocacy of\n         election or defeat of candidates, on the other, may often dissolve in\n         practical application, the functional equivalency standard gives the bene-\n         fit of the doubt to protecting rather than stifling speech, such that, when\n         the first amendment is implicated, the tie goes to the speaker rather\n         than the censor.\n\n         With respect to the communications and advertisements at issue, this\n         court concluded that they were not the functional equivalent of express\n         advocacy with respect to D’s reelection, insofar as they could not reason-\n         ably be construed as anything more than a rhetorical device intended\n         to communicate the merits of the plaintiffs’ candidacies as bulwarks\n         against the policies endorsed by D and his Democratic allies.\n\n         Three of the communications at issue revealed nothing that rendered\n         them the functional equivalent of express advocacy with respect to D’s\n         reelection, as they lacked any express references thereto, did not suggest\n         that a vote for C would be tantamount to a vote for D or Democratic\n         Party policies, and did not indicate in any way that D was running for\n         reelection in 2014 or that support for the plaintiffs would be integral to\n         defeating the candidacy of D or any other Democrat seeking office,\n         and, instead, those communications highlighted the plaintiffs’ role as a\n         legislative check and balance against policies endorsed by D and his\n         Democratic allies, such that the communications did not convey a differ-\n         ent meaning in 2014, when D was running for reelection as an incumbent,\n         than they would have conveyed during the 2012 or 2016 midterm election\n         cycles, when D was simply serving as the governor.\n\n         Although the remaining two communications presented a closer question,\n         insofar as they either used words somewhat evocative of an ongoing\n         negative campaign against D, such as promoting a new direction and\n         imploring voters to ‘‘change course’’ and stop D’s agenda, or expressly\n         referred to D’s campaign for governor, this court could not concluded\n         that those communications were the functional equivalent of express\n         advocacy with respect to D’s reelection because they reasonably might\n         be understood as urging electoral resistance to the leadership and initia-\n\x0cPage 4                         CONNECTICUT LAW JOURNAL                                      0, 0\n\n\n\n\n         6                                     ,0                         0 Conn. 1\n                    Markley v. State Elections Enforcement Commission\n             tives of D and his Democratic allies, and, to the extent that the references\n             to ‘‘change’’ and a ‘‘campaign’’ could be understood to be the functional\n             equivalent of express advocacy, the tie went to the speakers, that is,\n             the plaintiffs.\n                Argued September 13, 2023—officially released May 21, 2024\n\n                                      Procedural History\n\n            Appeal from a decision of the defendant finding the\n         plaintiffs in violation of state election laws and regula-\n         tions, brought to the Superior Court in the judicial dis-\n         trict of New Britain, where the court, Joseph M. Shortall,\n         judge trial referee, granted the defendant’s motion to\n         dismiss and, exercising the powers of the Superior\n         Court, rendered judgment dismissing the action, from\n         which the plaintiffs appealed; thereafter, this court\n         reversed the trial court’s judgment and remanded the\n         case for further proceedings; subsequently, the case\n         was and tried to the court, Hon. Joseph M. Shortall,\n         judge trial referee, who, exercising the powers of the\n         Superior Court, rendered judgment affirming the deci-\n         sion of the defendant, from which the plaintiffs appealed.\n         Reversed; judgment directed.\n           Charles Miller, pro hac vice, with whom were Mario\n         Cerame and, on the brief, Adam J. Tragone, pro hac\n         vice, for the appellants (plaintiffs).\n            Maura Murphy Osborne, deputy associate attorney\n         general, with whom, on the brief, was William Tong,\n         attorney general, for the appellee (defendant).\n                                            Opinion\n\n            ROBINSON, C. J. This appeal presents an issue of\n         first impression under the first amendment to the United\n         States constitution, namely, the extent to which the stat-\n         utes and regulations governing the public funding of\n         state elections in connection with the Citizens’ Election\n         Program (program), General Statutes § 9-700 et seq.,\n         may be applied to preclude publicly funded candidates\n\x0c0, 0                         CONNECTICUT LAW JOURNAL                                     Page 5\n\n\n\n\n       0 Conn. 1                            ,0                                      7\n                  Markley v. State Elections Enforcement Commission\n\n       from using their candidate committee funds to pay for\n       campaign advertisements that, as a rhetorical device,\n       invoke the name of a candidate in a different race to refer\n       more broadly to the policies or political party associated\n       with that candidate. The defendant, the State Elections\n       Enforcement Commission (commission), imposed fines\n       on the plaintiffs, Joe Markley and Rob Sampson, who\n       were publicly funded candidates for state legislative\n       office during the 2014 general election cycle, on the\n       ground that they had violated the statutes and regula-\n       tions governing the program when they utilized their\n       candidate committee funds to pay for communications\n       that criticized then Governor Dannel Malloy, who was\n       seeking reelection to that office in that same election\n       cycle, in the course of promoting their opposition to\n       his policies. The plaintiffs now appeal1 from the judg-\n       ment of the trial court upholding the decision of the\n       commission, claiming that the commission’s enforce-\n       ment of the state election laws in that manner violated\n       their first amendment rights. Although a compelling\n       governmental interest is served by a condition that pre-\n       cludes publicly funded candidates from using program\n       funds to support or oppose candidates in other races,\n       we conclude that the commission violated the plaintiffs’\n       first amendment rights with respect to the five adver-\n       tisements at issue in this case because they could rea-\n       sonably be understood to be something other than an\n       appeal to vote against Governor Malloy. Accordingly,\n       we reverse the judgment of the trial court.\n         The record reveals the following undisputed facts\n       and procedural history. During the 2014 general election\n       cycle, Markley was an unopposed candidate for state\n       senator from the Sixteenth Senatorial District and regis-\n       tered the candidate committee ‘‘Joe Markley for State\n          1\n            The plaintiffs appealed from the judgment of the trial court to the Appel-\n       late Court, and we transferred the appeal to this court pursuant to General\n       Statutes § 51-199 (c) and Practice Book § 65-1.\n\x0cPage 6                    CONNECTICUT LAW JOURNAL                          0, 0\n\n\n\n\n         8                             ,0                      0 Conn. 1\n                 Markley v. State Elections Enforcement Commission\n\n         Senate 2014.’’ Sampson, who was an incumbent state\n         representative from the Eightieth General Assembly\n         District, was seeking reelection to that office during the\n         2014 general election cycle and registered the candidate\n         committee ‘‘Sampson for CT.’’ Sampson’s opponent in\n         that race was John ‘‘Corky’’ Mazurek, who is the com-\n         plainant before the commission in this case. Each of\n         the plaintiffs’ campaign committees applied for and\n         received public funding grants from the program, Mar-\n         kley in the amount of $56,814, and Sampson in the\n         amount of $27,850.\n            During the 2014 general election cycle, the plaintiffs\n         published five communications or advertisements that\n         are at issue in this appeal. The first communication,\n         exhibit 2 before the commission, was a large, double-\n         sided postcard, jointly paid for by the plaintiffs’ respec-\n         tive committees, the back side of which stated that\n         the plaintiffs ‘‘are who we need to turn Connecticut\n         around!’’ In addition to touting the plaintiffs’ work as\n         state legislators on behalf of Southington’s schools,\n         seniors, and veterans, and their opposition to criminal\n         justice reforms and the New Britain""",
                {
                    "OpinionCluster": {
                        "date_filed": date(2024, 5, 21),
                        "date_filed_is_approximate": False,
                        "judges": "Robinson; McDonald; Mullins; Ecker; Alexander",
                        "syllabus": "The plaintiffs, M and S, candidates for state legislative offices in the 2014 general election, appealed to the trial court from the decision of the defendant, the State Elections Enforcement Commission, which assessed fines against the plaintiffs upon determining that they had violated certain state statutes and regulations governing campaign financing and the Citizens' Election Program (program) (§ 9-700 et seq.). The plaintiffs' respective campaign committees had each applied for and received public funding grants through the program. During the 2014 election cycle, the plaintiffs' campaign committees published certain communications and advertisements that made various references to the record and policies of D, then the governor, who was running for reelection at that time. The communications both touted the plaintiffs' respective accomplishments and positions and referred to their opposi- tion to the agenda advanced by D and D's Democratic allies, including tax hikes and increased spending. One of the communications high- lighted votes taken by S's opponent in the 2014 election, C, when C was serving as a state representative. C filed a complaint with the commission, alleging that the communications were impermissible cam- paign expenditures under the program. C relied on an advisory opinion previously issued by the commission, in which it interpreted the statutes (§§ 9-601b and 9-607 (g)) defining the term ''expenditure'' and governing the permissibility of campaign expenditures, as well as the state regula- tions (§§ 9-706-1 and 9-706-2) implementing the program, and concluded that, in the absence of a statutory exception to the definition of ''expendi- ture,'' funds in a candidate committee's account may not be used to make a communication that is not directly related to the candidate's own electoral race and that also promotes the defeat of or attacks a candidate who is not a direct opponent of the candidate sponsoring the communication but who is running in a different race. After a hearing, the commission found that the plaintiffs had violated the applicable statutes and regulations by using their candidate committee funds to pay for communications that criticized D in the course of promoting their opposition to D's policies. On appeal to the trial court, the plaintiffs claimed that the statutes and regulations imposing expenditure limita- tions as a condition of receiving public funding violated their rights under the first amendment to the United States constitution by restricting their ability to speak about other, nonopposing candidates. The trial court agreed with the commission's conclusion that the plaintiffs had violated the applicable statutes and regulations, insofar as the communi- cations constituted the functional equivalent of express advocacy for the defeat of D in his reelection bid, and the trial court further concluded that the program constituted a valid, alternative route by which the plaintiffs voluntarily had elected to exercise their first amendment rights and that the program's conditions did not abridge those rights. Accord- ingly, the trial court rendered judgment upholding the commission's decision, from which the plaintiffs appealed. On appeal, the plaintiffs claimed, inter alia, that the commission's enforcement of the applicable statutes and regulations to preclude publicly funded candidates from using their candidate committee funds to pay for campaign communica- tions, which, as a rhetorical device, invoke the name of a candidate in a different electoral race to refer more broadly to the policies or political party associated with that candidate, violated their first amendment rights. Held that the commission's enforcement of the applicable statutes and regulations in accordance with its advisory opinion imposed an unconsti- tutional condition in violation of the first amendment to the extent that it penalized the plaintiffs for mentioning D's name in a manner that was not the functional equivalent of speech squarely directed at D's reelection campaign, and, accordingly, this court reversed the trial court's judgment and remanded the case with direction to sustain the plaintiffs' adminis- trative appeal: Following an examination of the United States Supreme Court's decisions considering the constitutionality of various campaign finance reform laws under the first amendment and a discussion of the unconstitutional conditions doctrine, pursuant to which the government may not deny a benefit to a person on a basis that infringes his or her constitutionally protected freedom of speech, even if that person is not otherwise entitled to such a benefit, this court observed that, although laws that burden political speech, including expenditure limitations, ordinarily are subject to strict scrutiny, candidates who voluntarily accept public campaign funding also accept reasonable terms and conditions attendant to such programs that otherwise may abridge their free speech rights. Nevertheless, the fact that a candidate voluntarily participates in a gov- ernment program is not dispositive of the first amendment issue, when, as in the present case, the program restrictions at issue are not generalized expenditure limits but, rather, directly govern the specific content of a publicly financed candidate's communications, and, because public campaign financing laws that restrict political expression operate to burden a candidate's core first amendment speech, the court must look beyond voluntariness and apply strict scrutiny to determine whether the restrictions are narrowly tailored to achieve the traditional goals of public campaign financing, namely, promoting participation in the campaign financing program, reducing fundraising burdens and the corrupting effects of contributions and the pursuit of contributions on government decision making, facilitating candidate communications with the elector- ate, and protecting the fiscal integrity of the program. Prohibiting publicly funded candidates from engaging in campaign speech concerning other electoral races survives strict scrutiny if it is narrowly tailored to protect the public fisc by enforcing the limitations of the program, and limitations on campaign speech that refer to a candidate in another race are narrowly tailored to achieve that compel- ling state interest only when the speech at issue is unquestionably the functional equivalent of express advocacy or campaign speech concern- ing the candidate involved in the other race, rather than a rhetorical device intended to communicate where the speaker stands on the issues. Moreover, this court recognized that candidates must be able to commu- nicate where they stand on issues in relation to other candidates and public officials, and invoking prominent political figures by name will sometimes provide the most meaningful and effective way for a candidate to explain to voters their political ideals, policy commitments, and the values they hope to bring to the office they seek, even if some of those political figures may happen to be candidates elsewhere on the ballot in a particular election, and the rhetorical value of being able to categorize oneself in relation to other political candidates is especially great in state legislative races. Nonetheless, the commission could apply the standard articulated in its advisory opinion to preclude publicly funded candidates from using committee funds to promote the defeat of or to attack a candidate who is not a direct opponent of the candidate sponsoring the communication but who is engaged in a different electoral race, as that standard was not, on its face, an unconstitutional condition in violation of the first amendment, to the extent that it ensured that public funds are spent only on qualifying campaigns without exceeding the amount of the grant allotted per race, but, if that standard is applied in a way that muzzles a publicly funded candidate's political speech beyond that necessary to prevent the funding of campaign speech with respect to a clearly identi- fied candidate running in a different electoral race, it is a content based restriction that is an unconstitutional condition in violation of the first amendment. In determining whether campaign communications by a publicly funded candidate who uses the name of a candidate engaged in a different electoral race as a rhetorical device to refer to a set of policies opposed or supported by the publicly funded candidate constitutes impermissible electoral communications, rather than a constitutionally protected mes- sage in direct furtherance of the publicly funded candidate's own cam- paign for office, this court relied on the opinion announcing the judgment of the United States Supreme Court in Federal Election Commission v. Wisconsin Right to Life, Inc. (551 U.S. 449), which held that a court should find that a campaign communication is the functional equivalent of express advocacy of election or defeat of a candidate, rather than permissible discussion of issues and candidates who are intimately tied to public issues, only if the communication is susceptible of no reasonable interpretation other than as an appeal to vote for or against a specific can- didate. Furthermore, the functional equivalent of express advocacy standard is objective and focuses on the substance of the communication rather than on its effect or considerations of the speaker's intent to affect the election, and, although the distinction between permissible discussion of issues and candidates, on the one hand, and prohibited advocacy of election or defeat of candidates, on the other, may often dissolve in practical application, the functional equivalency standard gives the bene- fit of the doubt to protecting rather than stifling speech, such that, when the first amendment is implicated, the tie goes to the speaker rather than the censor. With respect to the communications and advertisements at issue, this court concluded that they were not the functional equivalent of express advocacy with respect to D's reelection, insofar as they could not reason- ably be construed as anything more than a rhetorical device intended to communicate the merits of the plaintiffs' candidacies as bulwarks against the policies endorsed by D and his Democratic allies. Three of the communications at issue revealed nothing that rendered them the functional equivalent of express advocacy with respect to D's reelection, as they lacked any express references thereto, did not suggest that a vote for C would be tantamount to a vote for D or Democratic Party policies, and did not indicate in any way that D was running for reelection in 2014 or that support for the plaintiffs would be integral to defeating the candidacy of D or any other Democrat seeking office, and, instead, those communications highlighted the plaintiffs' role as a legislative check and balance against policies endorsed by D and his Democratic allies, such that the communications did not convey a differ- ent meaning in 2014, when D was running for reelection as an incumbent, than they would have conveyed during the 2012 or 2016 midterm election cycles, when D was simply serving as the governor. Although the remaining two communications presented a closer question, insofar as they either used words somewhat evocative of an ongoing negative campaign against D, such as promoting a new direction and imploring voters to ''change course'' and stop D's agenda, or expressly referred to D's campaign for governor, this court could not concluded that those communications were the functional equivalent of express advocacy with respect to D's reelection because they reasonably might be understood as urging electoral resistance to the leadership and initia- tives of D and his Democratic allies, and, to the extent that the references to ''change'' and a ''campaign'' could be understood to be the functional equivalent of express advocacy, the tie went to the speakers, that is, the plaintiffs. Argued September 13, 2023—officially released May 21, 2024",
                        "procedural_history": "Appeal from a decision of the defendant finding the plaintiffs in violation of state election laws and regula- tions, brought to the Superior Court in the judicial dis- trict of New Britain, where the court, Joseph M. Shortall, judge trial referee, granted the defendant's motion to dismiss and, exercising the powers of the Superior Court, rendered judgment dismissing the action, from which the plaintiffs appealed; thereafter, this court reversed the trial court's judgment and remanded the case for further proceedings; subsequently, the case was and tried to the court, Hon. Joseph M. Shortall, judge trial referee, who, exercising the powers of the Superior Court, rendered judgment affirming the deci- sion of the defendant, from which the plaintiffs appealed. Reversed; judgment directed. Charles Miller, pro hac vice, with whom were Mario Cerame and, on the brief, Adam J. Tragone, pro hac vice, for the appellants (plaintiffs). Maura Murphy Osborne, deputy associate attorney general, with whom, on the brief, was William Tong, attorney general, for the appellee (defendant).",
                    }
                },
            ),
            # Example of secondary opinion where nothing can be extracted
            # https://www.courtlistener.com/opinion/9499073/northland-investment-corp-v-public-utilities-regulatory-authority/
            (
                """fPage 0                        CONNECTICUT LAW JOURNAL                                   0, 0\n\n\n\n\n         2                                   ,0                        0 Conn. 0\n             Northland Investment Corp. v. Public Utilities Regulatory Authority\n\n\n            ECKER, J., with whom ROBINSON, C. J., and MUL-\n         LINS, J., join, dissenting. As a matter of good govern-\n         ment, I have no quarrel with the majority’s conclusion\n         that the result it reaches today advances a legitimate\n         and even praiseworthy public policy. If a residential\n         landlord who pays the utility bill for a multiunit apart-\n         ment bui""",
                {"OpinionCluster": {}},
            ),
            # Example without syllabus
            # https://www.courtlistener.com/opinion/9447934/state-v-gamer
            (
                """The “officially released” date that appears near the be-\nginning of each opinion is the date the opinion will be pub-\nlished in the Connecticut Law Journal or the date it was\nreleased as a slip opinion. The operative date for the be-\nginning of all time periods for filing postopinion motions\nand petitions for certification is the “officially released”\ndate appearing in the opinion.\n\n   All opinions are subject to modification and technical\ncorrection prior to official publication in the Connecticut\nReports and Connecticut Appellate Reports. In the event of\ndiscrepancies between the advance release version of an\nopinion and the latest version appearing in the Connecticut\nLaw Journal and subsequently in the Connecticut Reports\nor Connecticut Appellate Reports, the latest version is to\nbe considered authoritative.\n\n   The syllabus and procedural history accompanying the\nopinion as it appears in the Connecticut Law Journal and\nbound volumes of official reports are copyrighted by the\nSecretary of the State, State of Connecticut, and may not\nbe reproduced and distributed without the express written\npermission of the Commission on Official Legal Publica-\ntions, Judicial Branch, State of Connecticut.\n***********************************************\n\x0c             STATE OF CONNECTICUT v.\n               CHARLES GAMER, JR.\n                    (SC 20771)\n           Robinson, C. J., and D’Auria, Mullins, Ecker,\n               Alexander, Dannehy and Alvord, Js.\n      Argued October 20—officially released December 5, 2023\n\n                       Procedural History\n\n   Information charging the defendant with violation of\nprobation, brought to the Superior Court in the judicial\ndistrict of Stamford-Norwalk, geographical area num-\nber twenty, where the case was tried to the court,\nMcLaughlin, J.; judgment revoking the defendant’s pro-\nbation, from which the defendant appealed to the Appel-\nlate Court, Bright, C. J., and Moll and Pellegrino, Js.,\nwhich affirmed the trial court’s judgment, and the defen-\ndant, on the granting of certification, appealed to this\ncourt. Appeal dismissed.\n  James B. Streeto, senior assistant public defender,\nwith whom, on the brief, was Meaghan Kirby, for the\nappellant (defendant).\n  Laurie N. Feldman, assistant state’s attorney, with\nwhom, on the brief, were Suzanne M. Vieux, supervi-\nsory assistant state’s attorney, and Elizabeth Moran,\nformer assistant state’s attorney, for the appellee (state).\n\x0c                          Opinion\n\n   PER CURIAM. The defendant, Charles Gamer, Jr""",
                {
                    "OpinionCluster": {
                        "date_filed": date(2023, 12, 5),
                        "date_filed_is_approximate": False,
                        "judges": "Robinson; D’Auria; Mullins; Ecker; Alexander; Dannehy; Alvord",
                        "procedural_history": "Information charging the defendant with violation of probation, brought to the Superior Court in the judicial district of Stamford-Norwalk, geographical area num- ber twenty, where the case was tried to the court, McLaughlin, J.; judgment revoking the defendant's pro- bation, from which the defendant appealed to the Appel- late Court, Bright, C. J., and Moll and Pellegrino, Js., which affirmed the trial court's judgment, and the defen- dant, on the granting of certification, appealed to this court. Appeal dismissed. James B. Streeto, senior assistant public defender, with whom, on the brief, was Meaghan Kirby, for the appellant (defendant). Laurie N. Feldman, assistant state's attorney, with whom, on the brief, were Suzanne M. Vieux, supervi- sory assistant state's attorney, and Elizabeth Moran, former assistant state's attorney, for the appellee (state).",
                    }
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.connappct": [
            (
                # https://www.courtlistener.com/opinion/9501662/coney-v-commissioner-of-correction/?q=court_id%3Aconnappct&type=o&order_by=dateFiled%20desc&stat_Published=on
                """Connecticut Law Jour-\nnal and subsequently in the Connecticut Reports or\nConnecticut Appellate Reports are copyrighted by the\nSecretary of the State, State of Connecticut, and may\nnot be reproduced or distributed without the express\nwritten permission of the Commission on Official Legal\nPublications, Judicial Branch, State of Connecticut.\n************************************************\n\x0cPage 0                        CONNECTICUT LAW JOURNAL                                    0, 0\n\n\n\n\n         2                         ,0                           0 Conn. App. 1\n                           Coney v. Commissioner of Correction\n\n\n         PAUL CONEY v. COMMISSIONER OF CORRECTION\n                         (AC 41747)\n                               Alvord, Cradle and Suarez, Js.\n\n                                           Syllabus\n\n         The petitioner, who had been convicted, following a jury trial, of the crimes\n            of murder and criminal possession of a pistol or revolver, filed a fourth\n            petition for a writ of habeas corpus. The habeas court, upon the request\n            of the respondent, the Commissioner of Correction, issued an order to\n            show cause why the petition should not be dismissed as untimely given\n            that it had been filed beyond the time limit for successive petitions set\n            forth in the applicable statute (§ 52-470 (d)). The court held an eviden-\n            tiary hearing, during which the petitioner testified that he had filed a\n            timely third habeas petition but withdrew it prior to trial on the advice\n            of his prior habeas counsel. The petitioner further testified that counsel\n            did not discuss § 52-470 (d) and that, if the petitioner had known that\n            withdrawing his third petition and refiling would result in an untimely\n            petition, he would not have done so. The habeas court dismissed the\n            fourth habeas petition as untimely, concluding that the petitioner had\n            failed to demonstrate good cause for the delay in filing the petition.\n            Thereafter, the petitioner, on the granting of certification, appealed to\n            this court, which affirmed the judgment of the habeas court. The peti-\n            tioner, on the granting of certification, appealed to the Supreme Court,\n            which granted the petition for certification, vacated the judgment of\n            this court, and remanded the case to this court for further consideration\n            in light of Rose v. Commissioner of Correction (348 Conn. 333). Held\n            that, after further consideration of the issue raised in this appeal, the\n            proper remedy was to remand the matter to the habeas court for a\n            new hearing and good cause determination under § 52-470 (d) and (e),\n            consistent with the principles set forth in Rose, Rapp v. Commissioner\n            of Correction (224 Conn. App. 336), and Hankerson v. Commissioner\n            of Correction (223 Conn. App. 562).\n                      Argued April 8—officially released May 14, 2024\n\n                                     Procedural History\n\n            Petition for a writ of habeas corpus, brought to the\n         Superior Court in the judicial district of Tolland, where\n         the court, Sferrazza, J., rendered judgment dismissing\n         the petition; thereafter, the petitioner, on the granting\n         of certification, appealed to this court, Alvord, Elgo and\n         Albis, Js., which affirmed the judgment of the habeas\n         court; subsequently, on the granting of certification,\n\x0c0, 0                    CONNECTICUT LAW JOURNAL                    Page 1\n\n\n\n\n       0 Conn. App. 1                       ,0                3\n                    Coney v. Commissioner of Correction\n\n       the petitioner appealed to the Supreme Court, which\n       granted the petition to appeal, vacated the judgment of\n       this court and remanded the case to this court for fur-\n       ther proceedings. Reversed; further proceedings.\n         Judie Marshall, assigned counsel, for the appellant\n       (petitioner).\n         Linda F. Rubertone, senior assistant state’s attorney,\n       for the appellee (respondent).\n                                 Opinion\n\n         SUAREZ, J. This appeal returns to this court on\n       remand from our Supreme Court with direction to fur-\n       ther consider the claim raised by the petitioner, Paul\n       Coney, that the habeas court erred in dismissing his\n       petition for a writ of habeas corpus as untimely pursu-\n       ant to General Statutes § 52-470 (d) and (e) because\n       he failed to demonstrate good cause to overcome the\n       statutory presumption of an unreasonable delay. See\n       Coney v. Commissioner of Correction, 348 Conn. 946,\n       308 A.3d 35 (2024). We reverse the judgment of the\n       habeas court and remand the matter for a new hearing\n       and good cause determinat""",
                {
                    "OpinionCluster": {
                        "date_filed": date(2024, 5, 14),
                        "date_filed_is_approximate": False,
                        "procedural_history": "Petition for a writ of habeas corpus, brought to the Superior Court in the judicial district of Tolland, where the court, Sferrazza, J., rendered judgment dismissing the petition; thereafter, the petitioner, on the granting of certification, appealed to this court, Alvord, Elgo and Albis, Js., which affirmed the judgment of the habeas court; subsequently, on the granting of certification, the petitioner appealed to the Supreme Court, which granted the petition to appeal, vacated the judgment of this court and remanded the case to this court for fur- ther proceedings. Reversed; further proceedings. Judie Marshall, assigned counsel, for the appellant (petitioner). Linda F. Rubertone, senior assistant state's attorney, for the appellee (respondent).",
                        "syllabus": "The petitioner, who had been convicted, following a jury trial, of the crimes of murder and criminal possession of a pistol or revolver, filed a fourth petition for a writ of habeas corpus. The habeas court, upon the request of the respondent, the Commissioner of Correction, issued an order to show cause why the petition should not be dismissed as untimely given that it had been filed beyond the time limit for successive petitions set forth in the applicable statute (§ 52-470 (d)). The court held an eviden- tiary hearing, during which the petitioner testified that he had filed a timely third habeas petition but withdrew it prior to trial on the advice of his prior habeas counsel. The petitioner further testified that counsel did not discuss § 52-470 (d) and that, if the petitioner had known that withdrawing his third petition and refiling would result in an untimely petition, he would not have done so. The habeas court dismissed the fourth habeas petition as untimely, concluding that the petitioner had failed to demonstrate good cause for the delay in filing the petition. Thereafter, the petitioner, on the granting of certification, appealed to this court, which affirmed the judgment of the habeas court. The peti- tioner, on the granting of certification, appealed to the Supreme Court, which granted the petition for certification, vacated the judgment of this court, and remanded the case to this court for further consideration in light of Rose v. Commissioner of Correction (348 Conn. 333). Held that, after further consideration of the issue raised in this appeal, the proper remedy was to remand the matter to the habeas court for a new hearing and good cause determination under § 52-470 (d) and (e), consistent with the principles set forth in Rose, Rapp v. Commissioner of Correction (224 Conn. App. 336), and Hankerson v. Commissioner of Correction (223 Conn. App. 562). Argued April 8—officially released May 14, 2024",
                        "judges": "Alvord; Cradle; Suarez",
                    }
                },
            ),
            (
                # 2 docket numbers
                # https://www.courtlistener.com/opinion/9497599/lepkowski-v-planning-commission/?q=court_id%3Aconnappct&type=o&order_by=dateFiled+desc&stat_Published=on&page=2
                """Connecticut Law Jour-\nnal and subsequently in the Connecticut Reports or\nConnecticut Appellate Reports are copyrighted by the\nSecretary of the State, State of Connecticut, and may\nnot be reproduced or distributed without the express\nwritten permission of the Commission on Official Legal\nPublications, Judicial Branch, State of Connecticut.\n************************************************\n\x0cPage 0                         CONNECTICUT LAW JOURNAL                                     0, 0\n\n\n\n\n         2                          ,0                            0 Conn. App. 1\n                             Lepkowski v. Planning Commission\n\n\n         BRIAN LEPKOWSKI v. PLANNING COMMISSION OF\n                THE TOWN OF EAST LYME ET AL.\n                         (AC 46146)\n                         (AC 46159)\n                          Bright, C. J., and Moll and Westbrook, Js.\n\n                                           Syllabus\n\n         Pursuant to a provision of the East Lyme Subdivision Regulations (§ 4-14-\n            3), ‘‘[s]ubdivisions of 20 lots or more where more than 50% of the\n            parcel(s) to be subdivided consist of environmentally sensitive resources\n            such as wetlands, steep slopes (>25%), watercourses, flood hazard areas\n            or ridge lines, shall be subject to an [Environmental Review Team]\n            evaluation . . . .’’\n         The plaintiff appealed to the Superior Court from a decision of the defendant\n            Planning Commission of the Town of East Lyme, approving the defen-\n            dant R Co.’s resubdivision application. The plaintiff, an abutting land-\n            owner, opposed the application, claiming, inter alia, that, pursuant to\n            § 4-14-3 of the subdivision regulations, the defendants were required to\n            obtain an evaluation to assess the natural resources on the property\n            before the application was approved. The defendants were unable to\n            obtain such an evaluation prior to the approval of the application\n            because, when the commission contacted E Co., the entity that per-\n            formed the evaluations, E Co. informed the commission that it was\n            forgoing such evaluations until it had time to develop a new protocol\n            for the reviews. E Co. did not specify a date on which it would resume\n            conducting the evaluations. In light of this, the commission determined\n            that it was impossible for R Co. to comply with § 4-14-3, and it approved\n            the application. The Superior Court sustained the plaintiff’s appeal only\n            with respect to his claim regarding R Co.’s failure to obtain an evaluation.\n            The court determined that § 4-14-3 applied to the application, that the\n            evaluation was a mandatory requirement pursuant to § 4-14-3, that the\n            subdivision regulations did not expressly convey to the commission the\n            authority to waive the requirement, and that, therefore, the commission\n            illegally waived § 4-14-3. On the granting of certification, the defendants\n            filed separate appeals to this court. Held that the Superior Court improp-\n            erly sustained the plaintiff’s appeal with respect to his claim premised\n            on § 4-14-3 of the subdivision regulations: the commission complied\n            with § 4-14-3 of the subdivision regulations, which required it to request\n            an evaluation in connection with R Co.’s application and to give E Co.\n            a reasonable opportunity to perform the evaluation but did not mandate\n            that the evaluation had to be completed, as, in contrast to other provi-\n            sions in § 4-14 of the East Lyme Subdivision Regulations, § 4-14-3 does\n            not indicate that a report with respect to an evaluation must be submitted\n            to the commission, nor does it restrict the commission’s ability to act\n\x0c0, 0                       CONNECTICUT LAW JOURNAL                                    Page 1\n\n\n\n\n       0 Conn. App. 1                               ,0                           3\n                         Lepkowski v. Planning Commission\n          on the application if an evaluation is not performed or assign the weight\n          that the commission must afford to such a report; moreover, the interpre-\n          tation that the evaluation was not mandatory aligned with the broader\n          dictionary definitions of the phrase ‘‘subject to’’ as used in § 4-14-3;\n          furthermore, as a municipal legislative enactment, § 4-14-3 was entitled\n          to a presumption of validity and construing the regulation to mandate\n          the completion of an evaluation would have rendered the provision\n          invalid as an impermissible delegation of authority by the commission\n          to E Co.; accordingly, by requesting the evaluation, the commission\n          complied with § 4-14-3 despite that E Co. did not perform the evaluation\n          and indicated that it had no intention of doing so until it established a\n          new protocol for such evaluations at some unspecified future date.\n                Argued January 10—officially released April 30, 2024\n\n                                  Procedural History\n\n          Appeal from the decision of the named defendant\n       approving a resubdivision application filed by the defen-\n       dant Real Estate Service of Conn., Inc., brought to the\n       Superior Court in the judicial district of New London\n       and tried to the court, O’Hanlan, J.; judgment sus-\n       taining in part the plaintiff’s appeal, from which the\n       defendants, on the granting of certification, filed sepa-\n       rate appeals to this court. Reversed in part; judgment\n       directed.\n         Mark S. Zamarka, for the appellant in Docket No.\n       AC 46146 and the appellee in Docket No. AC 46159\n       (named defendant).\n         Matthew Ranelli, with whom was Chelsea C. McCal-\n       lum, for the appellant in Docket No. AC 46159 and the\n       appellee in Docket No. AC 46146 (defendant Real Estate\n       Service of Conn., Inc.).\n          Paul H. D. Stoughton, with whom, on the brief, was\n       John F. Healey, for the appellee in both appeals (plain-\n       tiff).\n                                        Opinion\n\n          MOLL, J. The defendants, the Planning Commission\n       of the Town of East Lyme (commission) and Real Estate\n\x0cPage 2                        CONNECTICUT LAW JOURNAL                                     0, 0\n\n\n\n\n         4                 """,
                {
                    "OpinionCluster": {
                        "date_filed": date(2024, 4, 30),
                        "date_filed_is_approximate": False,
                        "procedural_history": "Appeal from the decision of the named defendant approving a resubdivision application filed by the defen- dant Real Estate Service of Conn., Inc., brought to the Superior Court in the judicial district of New London and tried to the court, O'Hanlan, J.; judgment sus- taining in part the plaintiff's appeal, from which the defendants, on the granting of certification, filed sepa- rate appeals to this court. Reversed in part; judgment directed. Mark S. Zamarka, for the appellant in Docket No. AC 46146 and the appellee in Docket No. AC 46159 (named defendant). Matthew Ranelli, with whom was Chelsea C. McCal- lum, for the appellant in Docket No. AC 46159 and the appellee in Docket No. AC 46146 (defendant Real Estate Service of Conn., Inc.). Paul H. D. Stoughton, with whom, on the brief, was John F. Healey, for the appellee in both appeals (plain- tiff).",
                        "syllabus": "Pursuant to a provision of the East Lyme Subdivision Regulations (§ 4-14- 3), ''[s]ubdivisions of 20 lots or more where more than 50% of the parcel(s) to be subdivided consist of environmentally sensitive resources such as wetlands, steep slopes (>25%), watercourses, flood hazard areas or ridge lines, shall be subject to an [Environmental Review Team] evaluation . . . .'' The plaintiff appealed to the Superior Court from a decision of the defendant Planning Commission of the Town of East Lyme, approving the defen- dant R Co.'s resubdivision application. The plaintiff, an abutting land- owner, opposed the application, claiming, inter alia, that, pursuant to § 4-14-3 of the subdivision regulations, the defendants were required to obtain an evaluation to assess the natural resources on the property before the application was approved. The defendants were unable to obtain such an evaluation prior to the approval of the application because, when the commission contacted E Co., the entity that per- formed the evaluations, E Co. informed the commission that it was forgoing such evaluations until it had time to develop a new protocol for the reviews. E Co. did not specify a date on which it would resume conducting the evaluations. In light of this, the commission determined that it was impossible for R Co. to comply with § 4-14-3, and it approved the application. The Superior Court sustained the plaintiff's appeal only with respect to his claim regarding R Co.'s failure to obtain an evaluation. The court determined that § 4-14-3 applied to the application, that the evaluation was a mandatory requirement pursuant to § 4-14-3, that the subdivision regulations did not expressly convey to the commission the authority to waive the requirement, and that, therefore, the commission illegally waived § 4-14-3. On the granting of certification, the defendants filed separate appeals to this court. Held that the Superior Court improp- erly sustained the plaintiff's appeal with respect to his claim premised on § 4-14-3 of the subdivision regulations: the commission complied with § 4-14-3 of the subdivision regulations, which required it to request an evaluation in connection with R Co.'s application and to give E Co. a reasonable opportunity to perform the evaluation but did not mandate that the evaluation had to be completed, as, in contrast to other provi- sions in § 4-14 of the East Lyme Subdivision Regulations, § 4-14-3 does not indicate that a report with respect to an evaluation must be submitted to the commission, nor does it restrict the commission's ability to act on the application if an evaluation is not performed or assign the weight that the commission must afford to such a report; moreover, the interpre- tation that the evaluation was not mandatory aligned with the broader dictionary definitions of the phrase ''subject to'' as used in § 4-14-3; furthermore, as a municipal legislative enactment, § 4-14-3 was entitled to a presumption of validity and construing the regulation to mandate the completion of an evaluation would have rendered the provision invalid as an impermissible delegation of authority by the commission to E Co.; accordingly, by requesting the evaluation, the commission complied with § 4-14-3 despite that E Co. did not perform the evaluation and indicated that it had no intention of doing so until it established a new protocol for such evaluations at some unspecified future date. Argued January 10—officially released April 30, 2024",
                        "judges": "Bright; Moll; Westbrook",
                    }
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.vt": [
            (
                # https://www.courtlistener.com/api/rest/v3/opinions/10566596/
                """NOTICE: This opinion is subject to motions for reargument under V.R.A.P. 40 as well as formal\nrevision before publication in the Vermont Reports. Readers are requested to notify the Reporter\nof Decisions by email at: JUD.Reporter@vtcourts.gov or by mail at: Vermont Supreme Court, 109\nState Street, Montpelier, Vermont 05609-0801, of any errors in order that corrections may be made\nbefore this opinion goes to press.\n\n\n                                            2024 VT 52\n\n                                          No. 23-AP-226\n\nState of Vermont   """,
                {
                    "Citation": "2024 VT 52",
                    "OpinionCluster": {"precedential_status": "Published"},
                },
            ),
            (
                # https://www.courtlistener.com/api/rest/v4/opinions/10823232/
                """VERMONT SUPREME COURT
                Case No.
                24-AP-136\n109 State Street\nMontpelier VT 05609-0801\n802-828-4774
                \nwww.vermontjudiciary.org\n\n\nNote: In the case title, an asterisk
                (*) indicates an appellant and a double asterisk (**) indicates a
                cross-\nappellant. Decisions of a three-justice panel are not to be considered as precedent before any tribunal.\n\n\n
                ENTRY ORDER\n\n
                in denying his request for a continuance and entering summary judgment for\ndefendants.\n\n       Affirmed.\n\n\n                                              BY THE COURT:\n\n\n\n                                              Harold E. Eaton, Jr., Associate Justice\n\n\n                                              William D. Cohen, Associate Justice\n\n\n                                              Nancy J. Waples, Associate Justice\n\n\n\n\n                                                6\n\f""",
                {
                    "OpinionCluster": {
                        "precedential_status": "Unpublished",
                        "judges": "Harold E. Eaton, Jr.; William D. Cohen; Nancy J. Waples",
                    }
                },
            ),
            (
                "\nVERMONT SUPREME COURT                                                      Case No.       25-AP-046\n109 State Street\nMontpelier VT 05609-0801\n802-828-4774\nwww.vermontjudiciary.org\n\n\nNote: In the case title, an asterisk (*) indicates an appellant and a double asterisk (**) indicates a cross-\nappellant. Decisions of a three-justice panel are not to be considered as precedent before any tribunal.\n\n\n                                           ENTRY ORDER\n\n\n                                  SEPTEMBER TERM, 2025\n\nXandra Velenchik v. Alan Velenchik*                 }    APPEALED FROM:\n                                                    }    Superior Court, Bennington Unit,\n                                                    }    Family Division\n                                                    }    CASE NO. 22-DM-02104\n                                                         Trial Judge: Howard A. Kalfus\n\n                                In the above-entitled cause, the Clerk will enter:\n\n       Husband appeals the property-division and maintenance portions of a final divorce order.\nWe affirm.\n\n        Following a three-day hearing, the family division issued an order containing the\nfollowing findings and conclusions. The parties married in 2001 and separated in 2021. They\nare both well-educated and in good health. Wife is a dentist in a solo practice in Manchester,\nVermont. With husband’s support, she graduated from dental school in 2003. In 2017, she\npurchased an existing dental practice and moved it to Manchester. Wife made physical\nimprovements to the office and purchased new dental equipment. Husband contributed some\nlabor to the physical improvements. The court credited wife’s expert’s testimony that the\npractice was worth $440,000, but that ninety percent of its value was in human capital. To\nrealize the full sale price, wife would need to be willing to stay involved in the practice during\nthe transition to a new provider, and agree to a noncompete clause prohibiting her from\npracticing dentistry within a twenty-mile radius. Absent these provisions, the value of the\npractice was only $45,000.\n\n       Affirmed.\n\n\n\n                                              BY THE COURT:\n\n\n\n                                              Paul L. Reiber, Chief Justice\n\n\n                                              William D. Cohen, Associate Justice\n\n\n                                              Nancy J. Waples, Associate Justice\n\n\n\n\n                                               5\n",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court, Bennington Unit, Family "
                        "Division"
                    },
                    "OpinionCluster": {
                        "judges": "Paul L. Reiber; William D. Cohen; Nancy J. "
                        "Waples",
                        "precedential_status": "Unpublished",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Howard A. Kalfus",
                        "docket_number": "22-DM-02104",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.vt_criminal": [
            (
                # https://www.courtlistener.com/api/rest/v3/clusters/7854285/
                """NOTICE: This opinion is subject to motions for reargument under V.R.A.P. 40 as well as formal\nrevision before publication in the Vermont Reports. Readers are requested to notify the Reporter\nof Decisions by email at: JUD.Reporter@vermont.gov or by mail at: Vermont Supreme Court, 109\nState Street, Montpelier, Vermont 05609-0801, of any errors in order that corrections may be made\nbefore this opinion goes to press.\n\n\n                                            2022 VT 35\n\n                                           No. 2021-059\n\nState of Vermont                                                 Supreme Court\n\n                                                                 On Appeal from\n   v.                                                            Superior Court, Chittenden Unit,\n                                                                 Criminal Division\n\nRandy F. Therrien    """,
                {
                    "Citation": "2022 VT 35",
                    "OpinionCluster": {"precedential_status": "Published"},
                    "Docket": {
                        "appeal_from_str": "Superior Court, Chittenden Unit, Criminal Division"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.vtsuperct_environmental": [
            (
                # https://www.courtlistener.com/opinion/10274910/in-re-windham-windsor-housing-trust-jo-appeal-deborah-lazar-laura/
                """NOTICE: This opinion is subject to motions for reargument under V.R.A.P. 40 as well as formal\nrevision before publication in the Vermont Reports. Readers are requested to notify the Reporter\nof Decisions by email at: JUD.Reporter@vtcourts.gov or by mail at: Vermont Supreme Court,\n109 State Street, Montpelier, Vermont 05609-0801, of any errors in order that corrections may\nbe made before this opinion goes to press.\n\n\n                                        2024 VT 73\n\n                                       No. 24-AP-079\n\nIn re Windham  """,
                {
                    "Citation": "2024 VT 73",
                    "Docket": {"court_id": "vt"},
                    "OpinionCluster": {"precedential_status": "Published"},
                },
            ),
            (
                "\nVERMONT SUPREME COURT                                                      Case No.       25-AP-060\n109 State Street\nMontpelier VT 05609-0801\n802-828-4774\nwww.vermontjudiciary.org\n\n\nNote: In the case title, an asterisk (*) indicates an appellant and a double asterisk (**) indicates a cross-\nappellant. Decisions of a three-justice panel are not to be considered as precedent before any tribunal.\n\n\n                                           ENTRY ORDER\n\n\n                                          JULY TERM, 2025\n\nIn re 181 Parker Hill Road Application    }             APPEALED FROM:\n(Anthony J. Vetrano* & Kathleen Vetrano*) }\n                                          }\n                                          }             Superior Court, Environmental Division\n                                          }\n                                          }             CASE NO. 23-ENV-00116\n                                                        Trial Judge: Thomas G. Walsh\n\n                                In the above-entitled cause, the Clerk will enter:\n",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court, Environmental Division"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Thomas G. Walsh",
                        "docket_number": "23-ENV-00116",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.vtsuperct_family": [
            (
                # https://www.courtlistener.com/opinion/4707491/jason-c-barrows-v-jessica-easton/
                """NOTICE: This opinion is subject to motions for reargument under V.R.A.P. 40 as well as formal\nrevision before publication in the Vermont Reports. Readers are requested to notify the Reporter\nof Decisions by email at: JUD.Reporter@vermont.gov or by mail at: Vermont Supreme Court, 109\nState Street, Montpelier, Vermont 05609-0801, of any errors in order that corrections may be made\nbefore this opinion goes to press.\n\n\n                                             2020 VT 2\n\n                                            No. 2019-149\n\nJason C. Barrows      """,
                {
                    "Citation": "2020 VT 2",
                    "OpinionCluster": {"precedential_status": "Published"},
                    "Docket": {"court_id": "vt"},
                },
            ),
            (
                "\nVERMONT SUPREME COURT                                                      Case No.       21-AP-202\n109 State Street\nMontpelier VT 05609-0801\n802-828-4774\nwww.vermontjudiciary.org\n\n\nNote: In the case title, an asterisk (*) indicates an appellant and a double asterisk (**) indicates a cross-\nappellant. Decisions of a three-justice panel are not to be considered as precedent before any tribunal.\n\n\n                                           ENTRY ORDER\n\n\n                                     JANUARY TERM, 2022\n\nIn re G.J., Juvenile                                }    APPEALED FROM:\n(G.J., Father* & M.J., Mother*)                     }\n                                                    }    Superior Court, Bennington Unit,\n                                                    }    Family Division\n                                                    }    CASE NO. 171-10-19 Bnjv\n                                                         Trial Judge: Kerry Ann McDonald-Cady\n\n                                In the above-entitled cause, the Clerk will enter:\n\n          Parents appeal the termination of their parental rights to their six-year-old son, G.J. We\n",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court, Bennington Unit, Family "
                        "Division"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Kerry Ann McDonald-Cady",
                        "docket_number": "171-10-19",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.vtsuperct_probate": [
            (
                # haven't found a proper example yet
                "\nNOTICE: This opinion is subject to motions for reargument under V.R.A.P. 40 as well as formal\nrevision before publication in the Vermont Reports. Readers are requested to notify the Reporter\nof Decisions by email at: JUD.Reporter@vermont.gov or by mail at: Vermont Supreme Court, 109\nState Street, Montpelier, Vermont 05609-0801, of any errors in order that corrections may be made\nbefore this opinion goes to press.\n\n\n                                             2017 VT 80\n\n                                            No. 2017-095\n\nIn re M.S., Juvenile                                              Supreme Court\n\n                                                                  On Appeal from\n                                                                  Superior Court, Windham Unit,\n                                                                  Family Division\n\n                                                                  June Term, 2017\n\n\nKatherine A. Hayes, J.\n\nMatthew Valerio, Defender General, and Katina Francis Ready, Appellate Defender, Montpelier,\n",
                {
                    "Citation": "2017 VT 80",
                    "Docket": {
                        "appeal_from_str": "Superior Court, Windham Unit, Family Division",
                        "court_id": "vt",
                    },
                    "OpinionCluster": {"precedential_status": "Published"},
                },
            )
        ],
        "juriscraper.opinions.united_states.state.vtsuperct_civil": [
            (
                # haven't found a proper example yet, let's use a negative example
                # where a neutral citation is within the range of search
                """Guildhall VT 0590\n802-676-3910 .vermontjudiciary.org\n\nLisa Rote v. Town of Concord\n\nDECISION ON MOTION TO DISMISS\nIn this case, plaintiff Lisa Rote\nFactual Background\nThe well-pleaded factual allegations in this case are few. For the purpose of this motion, the court accepts as true the following facts, drawn from the complaint and incorporate documents. See Coutu v. Town of Cavendish, 2011 VT 27,""",
                {},
            )
        ],
        "juriscraper.opinions.united_states.state.ny": [
            (
                # https://www.nycourts.gov/reporter/3dseries/2024/2024_04236.htm
                '<div>\n\nStefanik v Hochul (2024 NY Slip Op 04236)\n\n\n\n<table width="80%" border="1" cellspacing="2" cellpadding="5" align="center">\n<tr>\n<td align="center"><b>Stefanik v Hochul</b></td>\n</tr>\n<tr>\n<td align="center">2024 NY Slip Op 04236</td>\n</tr>\n<tr>\n<td align="center">Decided on August 20, 2024</td>\n</tr>\n<tr>\n<td align="center">Court of Appeals</td>\n</tr>\n<tr>\n<td align="center">Wilson, Ch. J.</td>\n</tr>\n\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and subject to revision before publication in the Official Reports.</td>\n</tr>\n</table>\n<br><br>\nDecided on August 20, 2024\n<div align="center"></div>\n<br>No. 86 \n\n<br><br><div align="center"><b>[*1]Elise Stefanik, et al., Appellants,\n<br><br>v<br><br>Kathy Hochul, &amp; c., et al., Respondents.\n</b></div><br><br>\n<br><br>\n<p>Michael Y. Hawrylchak, for appellants.</p>\n<p>Jeffrey W. Lang, for respondents Kathy Hochul et al.</p>\n<p>Nicholas J. Faso, for respondent Peter S. Kosinski.</p>\n<p>Aria C. Branch, for respondents Democratic Congressional Campaign Committee et al.</p>\n<p>Public Interest Legal Foundation, Common Cause New York, Richard Briffault, et al., Center for Election Confidence, Government Justice Center, Inc., amici curiae.</p>\n<br><br>\n\n<br>\n',
                {
                    "Docket": {
                        "docket_number": "No. 86",
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.nyappdiv_1st": [
            (
                # https://www.courtlistener.com/opinion/10034744/matter-of-michael-f/
                "Matter of Michael F.\n2024 NY Slip Op 04182\nDecided on August 08, 2024\nAppellate Division, First Department\nPublished by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.\nThis opinion is uncorrected and subject to revision before publication in the Official Reports.\n\n\nDecided and Entered: August 08, 2024\nBefore: Kern, J.P., Oing, Kapnick, Higgitt, Michael, JJ.\n\n<br>Docket No. D-01854/23 Appeal No. 2333 Case No. 2023-05467\n<br>\n[*1]In the Matter of Michael F., A Person Alleged to be a Juvenile Delinquent, Appellant.",
                {
                    "Docket": {
                        "docket_number": "Docket No. D-01854/23 Appeal No. 2333 Case No. 2023-05467",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nyappdiv_2nd": [
            (
                # https://www.courtlistener.com/opinion/10033897/awr-group-inc-v-240-echo-place-hous-dev-fund-corp/
                # https://www.nycourts.gov/reporter/3dseries/2024/2024_04118.htm
                "\nAWR Group, Inc. v 240 Echo Place Hous. Dev. Fund Corp.\n2024 NY Slip Op 04118\nDecided on August 7, 2024\nAppellate Division, Second Department\nPublished by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.\nThis opinion is uncorrected and subject to revision before publication in the Official Reports.\n\n\nDecided on August 7, 2024 SUPREME COURT OF THE STATE OF NEW YORK Appellate Division, Second Judicial Department\nMARK C. DILLON, J.P.\nCHERYL E. CHAMBERS\nLARA J. GENOVESI\nLOURDES M. VENTURA, JJ.\n\n<br>2023-03266\n<br>(Index No. 705239/20)\n<br>\n[*1]AWR Group, Inc., respondent,\n",
                {
                    "Docket": {
                        "docket_number": "Index No. 705239/20",
                    },
                },
            ),
            (
                #  https://www.courtlistener.com/api/rest/v4/opinions/6342850/
                'Judicial Department\n\n<br>COLLEEN D. DUFFY, J.P.\n<br>ANGELA G. IANNACCI\n<br>ROBERT J. MILLER\n<br>JOSEPH A. ZAYAS, JJ.\n\n<div align="center"></div>\n<br>2022-03440\tDECISION, ORDER &amp; JUDGMENT\n\n<br><br><div ',
                {
                    "Docket": {
                        "docket_number": "2022-03440",
                    }
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nyappdiv_3rd": [
            (
                # https://www.nycourts.gov/reporter/3dseries/2024/2024_04173.htm
                "\nMatter of Attorneys in Violation of Judiciary Law § 468-a (Miyazaki)\n2024 NY Slip Op 04173\nDecided on August 8, 2024\nAppellate Division, Third Department\nPublished by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.\nThis opinion is uncorrected and subject to revision before publication in the Official Reports.\n\n\nDecided and Entered:August 8, 2024\n\n<br>PM-154-24\n<br>\n[*1]In the Matter of Att",
                {
                    "Docket": {
                        "docket_number": "PM-154-24",
                    },
                },
            ),
            (
                # https://www.nycourts.gov/reporter/3dseries/2024/2024_04171.htm
                "\nMatter of First United Methodist Church in Flushing v Assessor, Town of Callicoon\n2024 NY Slip Op 04171\nDecided on August 8, 2024\nAppellate Division, Third Department\nPublished by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.\nThis opinion is uncorrected and subject to revision before publication in the Official Reports.\n\n\nDecided and Entered:August 8, 2024\n\n<br>CV-23-1597\n<br>\n",
                {
                    "Docket": {
                        "docket_number": "CV-23-1597",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.nyappdiv_4th": [
            (
                # https://www.courtlistener.com/opinion/10641306/xx/
                '<div><p>People v Correia (2025 NY Slip Op 04433)\n\n\n\n</p><table align="center">\n<tbody><tr>\n<td align="center"><b>People v Correia</b></td>\n</tr>\n<tr>\n<td align="center">2025 NY Slip Op 04433</td>\n</tr>\n<tr>\n<td align="center">Decided on July 25, 2025</td>\n</tr>\n<tr>\n<td align="center">Appellate Division, Fourth Department</td>\n</tr>\n\n<tr>\n<td align="center">Published by New York State Law Reporting Bureau pursuant to Judiciary Law § 431.</td>\n</tr>\n<tr>\n<td align="center">This opinion is uncorrected and subject to revision before publication in the Official Reports.</td>\n</tr>\n</tbody></table>\n<br><br>\nDecided on July 25, 2025\nSUPREME COURT OF THE STATE OF NEW YORK\nAppellate Division, Fourth Judicial Department\n\n<br>PRESENT: BANNISTER, J.P., SMITH, GREENWOOD, NOWAK, AND HANNAH, JJ.\n\n<div></div>\n<br>596 KA 23-00096\n\n<br><br><div><b>[*1]THE PEOPLE',
                {
                    "Docket": {
                        "docket_number": "596 KA 23-00096",
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_special.uscfc_vaccine": [
            (
                # https://ecf.cofc.uscourts.gov/cgi-bin/show_public_doc?2018vv1562-53-0=   / https://www.courtlistener.com/api/rest/v3/opinions/5119138/
                "       In the United States Court of Federal Claims\n                          OFFICE OF SPECIAL MASTERS\n\n*********************\nLINDA WIRTSHAFTER,                    *\n                                      *      No. 18-1562V\n                  Petitioner,         *      Special Master Christian J. Moran\n                                      *\nv.                                    *      Filed: September 22, 2021\n                                      *\nSECRETARY OF HEALTH                   *      Attorneys’ fees and costs; remand\nAND HUMAN SERVICES,                   *\n                                      *\n                  Respondent.         *\n*********************\nHoward D. Mishkind, Mishkind Law Firm Co., L.P.A., Beachwood, OH, for\npetitioner;\nRyan D. Pyles, United States Dep’t of Justice, Washington, DC, for respondent.\n\nPUBLISHED DECISION AWARDING ATTORNEYS’ FEES AND COSTS1\n\n      An April 16, 2021 decision found that Linda Wirtshafter was not eligible for\nan award of attorneys’ fees and costs because she did not establish that a\nreasonable basis supported the claim that",
                {
                    "OpinionCluster": {
                        "precedential_status": "Published",
                    },
                },
            ),
            (
                # https://www.courtlistener.com/api/rest/v3/opinions/4184749/
                "                 In the United States Court of Federal Claims\n                                    OFFICE OF SPECIAL MASTERS\n                                            No. 15-1404V\n                                         (not to be published)\n\n*****************************\n                            *\nJEFFREY TREADWAY,           *                                            Special Master Corcoran\n                            *\n                            *\n                Petitioner, *                                            Filed: May 16, 2017\n                            *\n           v.               *                                            Decision; Attorney’s Fees and Costs.\n                            *\n                            *\nSECRETARY OF HEALTH AND     *\nHUMAN SERVICES,             *\n                            *\n                Respondent. *\n                            *\n*****************************\n\nWilliam E. Cochran, Black McLaren, et al., P.C., Memphis, TN, for Petitioner.\n\nAlexis B. Babcock, U. S. Dep’t of Justice, Washington, DC, for Respondent.\n\n                  DECISION GRANTING ATTORNEY’S FEES AND COSTS 1\n\n       On November 11, 2015, Jeffrey Treadway filed a petition seeking compensation under the\nNational Vaccine Injury Compensation Program (the “Vaccine Program”), alleging that he suffers\nfrom Bell’s palsy as a result of his October 10, 2014 receipt of the influenza vaccine.2 The parties\neventually filed a stipulation for damages on February 14, 2017 (ECF No. 24), which I adopted as\nmy dec",
                {},
            ),
        ],
        "juriscraper.opinions.united_states.state.pasuperct": [
            (
                "J-A13044-21\n\n                                   2021 PA Super 113\n\n\n  COMMONWEALTH OF PENNSYLVANIA                 :   IN THE SUPERIOR COURT OF\n                                               :        PENNSYLVANIA\n                                               :\n  ",
                {
                    "Citation": "2021 PA Super 113",
                },
            )
        ],
        "juriscraper.opinions.united_states.state.sc": [
            (
                # https://www.courtlistener.com/api/rest/v4/opinions/10744852/
                "\n                    THE STATE OF SOUTH CAROLINA\n                         In The Supreme Court\n\n            The State, Respondent,\n\n            v.\n\n            Thomas Charles Felton Jones, Appellant.\n\n            Appellate Case No. 2020-000108\n\n\n\n                        Appeal from Greenville County\n                      Robin B. Stilwell, Circuit Court Judge\n\n\n                              Opinion No. 28203\n                     Heard June 6, 2023 – Filed May 8, 2024\n\n\n                                  REVERSED\n\n\n            Assistant Public Defender Andre Ta Nguyen, Assistant\n            Public Defender Jacob Goldstein, and Assistant Public\n            Defender John Christopher Shipman, all of Greenville, for\n            Appellant.\n\n            Attorney General Alan McCrory Wilson and Assistant\n            Deputy Attorney General Mark Reynolds Farthing, both\n            of Columbia, for Respondent.\n",
                {
                    "Docket": {
                        "appeal_from_str": "Greenville County",
                        "docket_number": "2020-000108",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Robin B. Stilwell"
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.sc_u": [
            (
                # https://www.courtlistener.com/api/rest/v4/opinions/10732544/
                "THIS OPINION HAS NO PRECEDENTIAL VALUE. IT SHOULD NOT BE\n   CITED OR RELIED ON AS PRECEDENT IN ANY PROCEEDING\n        EXCEPT AS PROVIDED BY RULE 268(d)(2), SCACR.\n\n                 THE STATE OF SOUTH CAROLINA\n                      In The Supreme Court\n\n        Robin Allen, Petitioner,\n\n        v.\n\n        Richard Winn Academy, Kristen Chaisson (in her\n        individual capacity and as Head of School), and John\n        Ryan II, Respondents.\n\n        Appellate Case No. 2023-000805\n\n\n\n     ON WRIT OF CERTIORARI TO THE COURT OF APPEALS\n\n\n                     Appeal from Fairfield County\n                Eugene C. Griffith, Jr., Circuit Court Judge\n\n\n                Memorandum Opinion No. 2024-MO-024\n       ",
                {
                    "Docket": {
                        "appeal_from_str": "Fairfield County",
                        "docket_number": "2023-000805",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Eugene C. Griffith, Jr."
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.scctapp_u": [
            (
                # https://www.courtlistener.com/api/rest/v4/opinions/10756176/
                "THIS OPINION HAS NO PRECEDENTIAL VALUE. IT SHOULD NOT BE\n   CITED OR RELIED ON AS PRECEDENT IN ANY PROCEEDING\n        EXCEPT AS PROVIDED BY RULE 268(d)(2), SCACR.\n\n                THE STATE OF SOUTH CAROLINA\n                    In The Court of Appeals\n\n        South Carolina Department of Social Services,\n        Respondent,\n\n        v.\n\n        Corey M. Nelson, Appellant.\n\n        In the interest of a minor under the age of eighteen.\n\n        Appellate Case No. 2024-000816\n\n\n\n                     Appeal From Richland County\n                  M. Scott Rankin, Family Court Judge\n\n\n ",
                {
                    "Docket": {
                        "appeal_from_str": "Richland County",
                        "docket_number": "2024-000816",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "M. Scott Rankin"
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.scctapp": [
            (
                # https://www.courtlistener.com/api/rest/v4/opinions/10744853/
                "                     THE STATE OF SOUTH CAROLINA\n                         In The Court of Appeals\n\n             Crescent Homes SC, LLC, Appellant,\n\n             v.\n\n             CJN, LLC, Respondent.\n\n             Appellate Case No. 2022-000897\n\n\n\n                        Appeal From Greenville County\n                    Charles B. Simmons, Jr., Master-in-Equity\n\n\n                               Opinion No. 6093\n                  Heard May 9, 2024 – Filed November 20, 2024\n\n\n                                   AFFIRMED\n\n\n             Ellis Reed-Hill Lesemann and Benjamin Houston Joyce,\n             both of Lesemann & Associates, LLC, of Charleston, for\n   ",
                {
                    "Docket": {
                        "appeal_from_str": "Greenville County",
                        "docket_number": "2022-000897",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Charles B. Simmons, Jr."
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.lactapp_1": [
            (
                # https://lafcca.hosted2.civiclive.com/common/pages/GetFile.ashx?key=RVMDALms
                "                                STATE OF LOUISIANA\n\n                                  COURT OF APPEAL\n\n                                    FIRST CIRCUIT\n\n                                    2017 CA 0050\n\n                         RICKY PATRICK, BY AND THROUGH\n                            GLENN PATRICK HIS AGENT\n\n                                        VERSUS\n\n                    J. PATRICK, INC. MACHINE, PUMP &\n              FABRICATION, MELISA PATRICK AND DALE PATRICK\n\n\n                                          Judgment Rendered:         NOV O 1 2017\n\n                                      ******\n                  On Appeal from the Eighteenth Judicial District Court\n",
                {
                    "OpinionCluster": {
                        "date_filed": "2017-11-01",
                        "date_filed_is_approximate": False,
                        "case_name": "Ricky Patrick, by and Through Glenn Patrick His Agent v. J. Patrick, Inc. Machine, Pump & Fabrication, Melisa Patrick and Dale Patrick",
                    },
                    "Docket": {
                        "case_name": "Ricky Patrick, by and Through Glenn Patrick His Agent v. J. Patrick, Inc. Machine, Pump & Fabrication, Melisa Patrick and Dale Patrick"
                    },
                },
            ),
            (
                # OCR noise in the caption: only the date is returned
                # https://lafcca.hosted2.civiclive.com/common/pages/GetFile.ashx?key=LVMDANGs
                "STATE OF LOUISIANA\nCOURT OF APPEAL\nFIRST CIRCUIT\n2017 CA 0007\n{tuJ                            RONALD HERNDON\n0\\ \\t                                 VERSUS\nJudgment Rendered: _·_SE_··P_2_1_2_0_17__\n*****\nOn Appeal from the\n",
                {
                    "OpinionCluster": {
                        "date_filed": "2017-09-21",
                        "date_filed_is_approximate": False,
                    },
                },
            ),
            (
                # misread year: nothing is returned
                "STATE OF LOUISIANA\nCOURT OF APPEAL\nFIRST CIRCUIT\nNO. 2016 CA 1530\nCONNIE B. VILLENUVE\nVERSUS\nMICHAEL EUGENE CASH AND BRENDA SUE CASH\nJudgment Rendered:   ,SEP 2 1 2011\n",
                {},
            ),
        ],
        "juriscraper.opinions.united_states.state.lactapp_2": [
            (
                # https://www.la2nd.org/wp-content/uploads/2025/04/56139-40ca.pdf,
                "Appealed from the\n                   Fourth Judicial District Court for the\n                       Parish of Ouachita, Louisiana\n                Trial Court Nos. 2015-3872 and 2024-2434\n\n                    Honorable Wilson Rambo, Judge\n\n                                *****\n\nDIANNE HILL                                          Counsel for Appellant,\n                                                     Darryl Michael Miller\n\nCUMMINS AND FITTS, LLC                               Counsel for Appellee,\nBy: Jessica L. Fitts                                 Cleo Miller\n\nTHE JONES LAW GROUP, LLC\nBy: Charles D. Jones\n\n\n                                *****\n\n         Before PITMAN, THOMPSON, and MARCOTTE, JJ.",
                {
                    "Docket": {
                        "appeal_from_str": "Fourth Judicial District Court for the Parish of Ouachita"
                    },
                    "OpinionCluster": {"judges": "PITMAN; THOMPSON; MARCOTTE"},
                },
            )
        ],
        "juriscraper.opinions.united_states.state.mont": [
            (
                # https://www.courtlistener.com/api/rest/v4/opinions/10801442/
                "\n                                                                                        08/26/2025\n\n\n                                         DA 23-0430\n                                                                                     Case Number: DA 23-0430\n\n\n              IN THE SUPREME COURT OF THE STATE OF MONTANA\n\n                                        2025 MT 189\n\n\n\nSTATE OF MONTANA,\n\n              Plaintiff and Appellee,\n\n         v.\n\nJEFFREY SCOTT ANDERSON,\n\n              Defendant and Appellant.\n\n\n\nAPPEAL FROM:          District Court of the Eighth Judicial District,\n                      In and For the County of Cascade, Cause No. CDC-22-346\n                      Honorable John A. Kutzman, Presiding Judge\n\n\nCOUNSEL OF RECORD:\n\n               For Appellant:\n\n                      James M. Siegman, Attorney at Law, Jackson, Mississippi\n\n               For Appellee:\n\n                      Austin Knudsen, Montana Attorney General, Katie F. Schulz,\n                      Assistant Attorney General, Helena, Montana\n\n                      Joshua A. Racki, Cascade County Attorney, Amanda Lofink, Deputy\n                      County Attorney, Great Falls, Montana\n",
                {
                    "Citation": "2025 MT 189",
                    "Docket": {
                        "appeal_from_str": "District Court of the Eighth Judicial District, In and For the County of Cascade",
                        "docket_number": "DA 23-0430",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "John A. Kutzman",
                        "docket_number": "CDC-22-346",
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.ga": [
            # https://www.courtlistener.com/opinion/3186280/in-the-matter-of-tony-c-jones/
            (
                "298 Ga. 313\nFINAL COPY\n\nS11Y1626, S13Y0138, S15Y1641",
                {
                    "Citation": "298 Ga. 313",
                },
            )
        ],
        "juriscraper.opinions.united_states.state.me": [
            (
                "MAINE SUPREME JUDICIAL COURT Decision: 2025 ME 25\nDocket: Sag-24-5\nSubmitted\nOn Briefs: November 25, 2024\nDecided: March 11, 2025\nPanel: STANFILL, C.J., and HORTON, CONNORS, and DOUGLAS, JJ.\nReporter of Decisions\nSTEPHEN A. CLARK JR. et al.\nv.\nTOWN OF PHIPPSBURG et al.\nCONNORS, J.\n[¶1] This appeal pursuant to Maine Rule of Civil Procedure 80B",
                {
                    "Docket": {
                        "date_argued": "2024-11-25",
                        "docket_number": "Sag-24-5",
                    },
                    "Opinion": {
                        "author_str": "CONNORS, J.",
                        "per_curiam": False,
                    },
                    "OpinionCluster": {
                        "judges": "STANFILL, C.J., and HORTON, CONNORS, and DOUGLAS, JJ.",
                    },
                },
            ),
            (
                "MAINE SUPREME JUDICIAL COURT Decision: 2025 ME 26\nDocket: Pen-24-253\nSubmitted\nOn Briefs: February 7, 2025\nDecided: March 13, 2025\nPanel: STANFILL, C.J., and MEAD, CONNORS, LAWRENCE, and DOUGLAS, JJ.\nReporter of Decisions\nSTATE OF MAINE\nv.\nJEFF BELONY\nPER CURIAM\n[¶1] Jeff Belony appeals from",
                {
                    "Opinion": {"author_str": "", "per_curiam": True},
                    "OpinionCluster": {
                        "judges": "STANFILL, C.J., and MEAD, CONNORS, LAWRENCE, and DOUGLAS, JJ.",
                    },
                    "Docket": {
                        "date_argued": "2025-02-07",
                        "docket_number": "Pen-24-253",
                    },
                },
            ),
            (
                "MAINE SUPREME JUDICIAL COURT Decision: 2025 ME 32\nDocket: Han-23-466\nArgued: October 8, 2024\nDecided: March 27, 2025\nReporter of Decisions\nPanel: STANFILL, C.J., and MEAD, HORTON, CONNORS, LAWRENCE, and DOUGLAS, JJ.\nSTATE OF MAINE\nv.\nCRAIG A. WOODARD\nSTANFILL, C.J.\n[¶1]",
                {
                    "Opinion": {
                        "author_str": "STANFILL, C.J.",
                        "per_curiam": False,
                    },
                    "OpinionCluster": {
                        "judges": "STANFILL, C.J., and MEAD, HORTON, CONNORS, LAWRENCE, and DOUGLAS, JJ.",
                    },
                    "Docket": {
                        "date_argued": "2024-10-08",
                        "docket_number": "Han-23-466",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.or": [
            # https://www.courtlistener.com/opinion/10160687/mclaughlin-v-wilson/
            (
                "\n                                        535\n\n   Argued and submitted May 15, at Mt. Hood Community College, Gresham,\n    Oregon; decision of Court of Appeals affirmed, judgment of circuit court\n  reversed in part, and case remanded to circuit court for further proceedings\n                               September 12, 2019\n\n\n\n                    Nicole McLAUGHLIN,\n                    Respondent on Review,\n                               v.\n                   Kenneth WILSON, M.D.,\n                     Petitioner on Review.\n           (CC 13C21746) (CA A160000) (SC S066047)\n                                    449 P3d 492\n\n     Plaintiff filed complaint alleging that defendant had retaliated against her\nORS 659A.030(1)(f). Defendant moved to dismiss the claim, arguing that his\nactions were not retaliation prohibited by that statute. The trial court granted\nthe motion. The Court of Appeals reversed. Held: (1) As used in ORS 659A.030\n(1)(f), “any person” includes individuals who are not employers; (2) “otherwise dis-\ncriminate” in ORS 659A.030(1)(f) does not require an employment relationship;\n(3) defendant’s conduct “otherwise discriminate[d]” against plaintiff.\n    The decision of the Court of Appeals is affirmed. The judgment of the circuit\ncourt is reversed in part, and the case is remanded to the circuit court for further\nproceedings.\n\n\n\n    On review from the Court of Appeals.*\n   Thomas M. Christ, Sussman Shank LLP, Portland,\nargued the cause and filed the briefs for petitioner on review.\n   Andrew Altschul, Buchanan Angeli Altschul & Sullivan\nLLP, Portland, argued the cause and filed the brief for\nrespondent on review.\n",
                {
                    "Citation": "449 P3d 492",
                    "Docket": {"appeal_from_str": "Oregon Court of Appeals"},
                },
            )
        ],
        "juriscraper.opinions.united_states.state.orctapp": [
            # https://www.courtlistener.com/opinion/10161013/state-v-oxford/pdf/
            (
                """"                                      184\n\n    On appellant’s petition for reconsideration filed June 29, reconsideration\nallowed, former opinion (302 Or App 407, 461 P3d 249) withdrawn; reversed and\n                           remanded October 7, 2020\n\n\n                       STATE OF OREGON,\n                        Plaintiff-Respondent,\n                                  v.\n                       NATHAN OXFORD,\n                    aka Nathan Daniel Oxford,\n                       Defendant-Appellant.\n                  Multnomah County Circuit Court\n                        140230856; A161408\n                                   474 P3d 465\n\n    Defendant, who was convicted of various sex crimes, seeks reconsideration""",
                {"Citation": "474 P3d 465"},
            ),
        ],
        "juriscraper.opinions.united_states.state.tenn": [
            (
                """"  IN THE SUPREME COURT OF TENNESSEE\n                      AT KNOXVILLE\n                  September 5, 2024 Session\nPAYTON CASTILLO v. DAVID LLOYD REX, M.D. ET AL.\n      Appeal by Permission from the Court of Appeals\n             Circuit Court for Hamilton County\n    No. 20C1270       Ward Jeffrey Holl""",
                {
                    "Docket": {
                        "appeal_from_str": "Circuit Court for Hamilton County"
                    },
                    "OpinionCluster": {"precedential_status": "Published"},
                },
            ),
            (
                """ 03/11/2025\n                   IN THE COURT OF APPEALS OF TENNESSEE\n                                AT JACKSON\n\n              MANOUCHEKA THERMITUS v. SCHILLER JEROME\n\n                     Appeal from the Chancery Court for Shelby County\n                      No. CH-22-0257 JoeDae L. Jenkins, Chancellor\n                          ___________________________________\n\n                                No. W2024-01508-COA-R3-CV\n                            ___________________________________\n\n\nAppellant, Schiller Jerome, has appealed an order of the Shelby County Chancery Court\nthat was entered on September 3, 2024. We determine that the trial court’s order does not\nconstitute a final appealable judgment. As a result, this Court lacks jurisdiction to consider\nthis appeal. The appeal is, therefore, dismissed.\n\n                  Tenn. R. App. P. 3 Appeal as of Right; Appeal Dismissed.\n\nJ. STEVEN STAFFORD, P.J., W.S.; KENNY ARMSTRONG, J.; CARMA DENNIS MCGEE, J.\n\nLinda Kendall Garner, Memphis, Tennessee, for the appellant, Schiller Jerome.\n\nZachary Michael Moore, Memphis, Tennessee, for the appellee, Manoucheka Thermitus.\n\n\n                                   MEMORANDUM OPINION1\n""",
                {
                    "Docket": {
                        "appeal_from_str": "Chancery Court for Shelby County"
                    },
                    "OpinionCluster": {"precedential_status": "Unpublished"},
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.tenncrimapp": [
            (
                """05/28/2025\nIN THE COURT OF CRIMINAL APPEALS OF TENNESSEE\nAT KNOXVILLE\nAssigned on Briefs May 20, 2025\nSTATE OF TENNESSEE v. TRA’SHAWN GLASS\nAppeal from the Criminal Court for Knox County\nNo. 125669 Steven Wayne Sword, Judge\n___________________________________\n""",
                {
                    "Docket": {
                        "appeal_from_str": "Criminal Court for Knox County"
                    },
                    "OpinionCluster": {"precedential_status": "Published"},
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.tennctapp": [
            (
                """05/28/2025\nIN THE COURT OF APPEALS OF TENNESSEE\nAT NASHVILLE\nApril 2, 2024 Session\nHEATHER MARIE BAILEY v. DANIEL MICHAEL BAILEY\nAppeal from the General Sessions Court for Warren County\nNo. 21-DV-9505 L. Craig Johnson, Judge1""",
                {
                    "Docket": {
                        "appeal_from_str": "General Sessions Court for Warren County"
                    },
                    "OpinionCluster": {"precedential_status": "Published"},
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.lactapp_4": [
            (
                """PLAQUEMINES PORT                         *       NO. 2024-CA-0614\nHARBOR & TERMINAL\nDISTRICT                                 *\n                                                 COURT OF APPEAL\nVERSUS                                   *\n                                                 FOURTH CIRCUIT\nTUAN NGUYEN                              *\n                                                 STATE OF LOUISIANA\n                                   *******\n\n\n\n                               APPEAL FROM\n                   25TH JDC, PARISH OF PLAQUEMINES\n                          NO. 68-734, DIVISION “A”\n                          Honorable Kevin D. Conner\n                                  ******\n                          Judge Monique G. Morial\n                                  ******\n(Court composed of Judge Daniel L. Dysart, Judge Rosemary Ledet, Judge Tiffany\nGautier Chase, Judge Nakisha Ervin-Knott, Judge Monique G. Morial)""",
                {
                    "Docket": {
                        "panel_str": "Judge Daniel L. Dysart; Judge Rosemary Ledet; Judge Tiffany Gautier Chase; Judge Nakisha Ervin-Knott; Judge Monique G. Morial"
                    },
                    "Opinion": {
                        "author_str": "Judge Monique G. Morial",
                        "type": "020lead",
                    },
                    "OpinionCluster": {
                        "judges": "Judge Daniel L. Dysart; Judge Rosemary Ledet; Judge Tiffany Gautier Chase; Judge Nakisha Ervin-Knott; Judge Monique G. Morial"
                    },
                },
            ),
            (
                """      STERLING DOUCETTE, * NO. 2024sCAs0585\nDAVID NIXON, AND LEON\nRICHARD * COURT OF APPEAL\n\nVERSUS * FOURTH CIRCUIT\n\nEASTOVER PROPERTY * STATE OF LOUISIANA\nOWNERS" ASSOCIATION,\nINC. AND EASTOVER *\nNEIGHBORHOOD\nIMPROVEMENT AND *\nSECURITY DISTRICT *******\n\n\nJCL LOBRANO, J., CONCURS IN THE RESULT""",
                {
                    "Docket": {},
                    "Opinion": {
                        "author_str": "Lobrano",
                        "type": "030concurrence",
                    },
                    "OpinionCluster": {},
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.indtc": [
            (
                """PETITIONERS APPEARING PRO SE: ATTORNEY FOR RESPONDENT:\nLAWRENCE PACHNIAK MARILYN S. MEIGHEN\nCulver, IN MEIGHEN & ASSOCIATES, P.C.\nCarmel, IN\n_____________________________________________________________________\nIN THE\nINDIANA TAX COURT\n_____________________________________________________________________\nLAWRENCE and GLENDA PACHNIAK, )\nPetitioners, )\nv. ) Cause No. 49T10-0904-TA-18\nMARSHALL COUNTY ASSESSOR, )\n)\n)\n)\n)\nRespondent. )\n______________________________________________________________________\nON APPEAL FROM A FINAL DETERMINATION OF\nTHE INDIANA BOARD OF TAX REVIEW\nNOT FOR PUBLICATION\nJune 8, 2010\nFISHER, J.\nLawrence and Glenda Pachniak (the Pachniaks) challenge the final""",
                {
                    "OpinionCluster": {"precedential_status": "Unpublished"},
                },
            ),
        ],
        # https://www.courtlistener.com/api/rest/v4/opinions/2684767/
        "juriscraper.opinions.united_states.state.neb": [
            (
                "\nNebraska Supreme Court Online Library\nwww.nebraska.gov/apps-courts-epub/\n09/01/2025 01:32 PM CDT\n\n\n\n\n                                                         - 182 -\n                               Nebraska Supreme Court Advance Sheets\n                                        319 Nebraska Reports\n                                                GENTELE V. GENTELE\n                                                 Cite as 319 Neb. 182\n\n\n\n\n                                         Tara Gentele, appellant, v.\n                                        Christopher Gentele, appellee.\n                                                     ___ N.W.3d ___\n\n                                           Filed June 13, 2025.    No. S-24-472.\n\n                 1. Waiver: Appeal and Error. Whether a party waived his or her right to\n                    appellate review is a question of law.\n                 2. Judgments: Appeal and Error. When reviewing questions of law, an\n                    appellate court resolves the questions independently of the lower court’s\n                    conclusions.\n                 3. ____: ____. Generally, under the acceptance of benefits rule, an appel-\n                    lant may not voluntarily accept the benefits of part of a judgment in the\n                    appellant’s favor and afterward prosecute an appeal or error proceeding\n                    from the part that is against the appellant.\n\n                 Appeal from the District Court for Lancaster County:\n               Andrew R. Jacobsen, Judge. Appeal dismissed.",
                {
                    "Citation": "319 Neb. 182",
                    "OpinionCluster": {
                        "headnotes": "1. Waiver: Appeal and Error. Whether a party waived his or her right to appellate review is a question of law.\n2. Judgments: Appeal and Error. When reviewing questions of law, an appellate court resolves the questions independently of the lower court’s conclusions.\n3. ____: ____. Generally, under the acceptance of benefits rule, an appellant may not voluntarily accept the benefits of part of a judgment in the appellant’s favor and afterward prosecute an appeal or error proceeding from the part that is against the appellant."
                    },
                    "Docket": {
                        "appeal_from_str": "District Court for Lancaster County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Andrew R. Jacobsen"
                    },
                },
            ),
            (
                # Older certified opinions start with the tail of the
                # previous opinion, which may cite other cases
                "\nNebraska Supreme Court Online Library\nwww.nebraska.gov/apps-courts-epub/\n11/23/2026 09:42 AM CST\n\n\n\n\n               12                             283 nebraska reports\n\n\n\n               did not abuse its discretion in overruling her motion. The dis-\n               trict court's order is affirmed.\n                                                                   Affirmed.\n                  Wright, J., not participating.\n\n               38\n                    See Strickland, supra note 21. See, also, State v. Yos-Chiguil,\n                    281 Neb. 618, 798 N.W.2d 832 (2011).\n\n\n\n\n                          Ronald Lovelace, appellee, v.\n                         City of Lincoln, Nebraska, appellant.\n                                                    809 N.W.2d 505\n\n                                        Filed January 13, 2012.   No. S-10-1241.\n\n                1. Workers' Compensation: Appeal and Error.\n\n   Appeal from the Workers' Compensation Court. Affirmed.",
                {
                    "Citation": "809 N.W.2d 505",
                    "OpinionCluster": {
                        "headnotes": "1. Workers' Compensation: Appeal and Error."
                    },
                },
            ),
            (
                # A page break after a line that ends with a period does not
                # end the headnote; the list ends at the procedural paragraph
                "\n                                    State of Nebraska, appellee, v.\n                                      John Doe, appellant.\n                                                    902 N.W.2d 140\n\n                                        Filed September 29, 2017.   No. S-15-610.\n\n                 1. Trial: Courts. A trial court has broad discretion.\n\n                              - 869 -\n\n                     297 Nebraska Reports\n                           STATE v. DOE\n                        Cite as 297 Neb. 868\n\n                    It may make discovery and evidentiary rulings.\n                 2. Courts. Nebraska courts have inherent judicial power.\n\n                              - 870 -\n\n                     297 Nebraska Reports\n                           STATE v. DOE\n                        Cite as 297 Neb. 868\n\n                 Appeal from the District Court for Douglas County:\n               Thomas A. Otepka, Judge. Affirmed.\n\n   Jane Roe for appellant.",
                {
                    "Citation": "902 N.W.2d 140",
                    "OpinionCluster": {
                        "headnotes": "1. Trial: Courts. A trial court has broad discretion. It may make discovery and evidentiary rulings.\n2. Courts. Nebraska courts have inherent judicial power."
                    },
                    "Docket": {
                        "appeal_from_str": "District Court for Douglas County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Thomas A. Otepka"
                    },
                },
            ),
        ],
        # https://www.courtlistener.com/api/rest/v4/opinions/2810802/
        "juriscraper.opinions.united_states.state.nebctapp": [
            (
                "\nNebraska Supreme Court Online Library\nwww.nebraska.gov/apps-courts-epub/\n09/01/2025 01:32 PM CDT\n\n\n\n\n                                                         - 182 -\n                               Nebraska Supreme Court Advance Sheets\n                                        319 Nebraska Reports\n                                                GENTELE V. GENTELE\n                                                 Cite as 319 Neb. 182\n\n\n\n\n                                         Tara Gentele, appellant, v.\n                                        Christopher Gentele, appellee.\n                                                     ___ N.W.3d ___\n\n                                           Filed June 13, 2025.    No. S-24-472.\n\n                 1. Waiver: Appeal and Error. Whether a party waived his or her right to\n                    appellate review is a question of law.\n                 2. Judgments: Appeal and Error. When reviewing questions of law, an\n                    appellate court resolves the questions independently of the lower court’s\n                    conclusions.\n                 3. ____: ____. Generally, under the acceptance of benefits rule, an appel-\n                    lant may not voluntarily accept the benefits of part of a judgment in the\n                    appellant’s favor and afterward prosecute an appeal or error proceeding\n                    from the part that is against the appellant.\n\n                 Appeal from the District Court for Lancaster County:\n               Andrew R. Jacobsen, Judge. Appeal dismissed.",
                {
                    "Citation": "319 Neb. 182",
                    "OpinionCluster": {
                        "headnotes": "1. Waiver: Appeal and Error. Whether a party waived his or her right to appellate review is a question of law.\n2. Judgments: Appeal and Error. When reviewing questions of law, an appellate court resolves the questions independently of the lower court’s conclusions.\n3. ____: ____. Generally, under the acceptance of benefits rule, an appellant may not voluntarily accept the benefits of part of a judgment in the appellant’s favor and afterward prosecute an appeal or error proceeding from the part that is against the appellant."
                    },
                    "Docket": {
                        "appeal_from_str": "District Court for Lancaster County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Andrew R. Jacobsen"
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.texbizct": [
            (
                """\nThe Business Court of Texas,\n11th Division\nWESTLAKE LONGVIEW CORP. and §\nWESTLAKE CHEMICAL OPCO LP,  §\nPlaintiffs,             § Cause No. 24-BC11B-0023 \nv.                          §\nEASTMAN CHEMICAL CO.,       §\nDefendant.              §\n═══════════════════════════════════════\nOPINION ON MOTION FOR PROTECTIVE ORDER\n══\nsuch evidence in the future, if a party moves to modify the protective order to allow\nspecific in-house attorneys access to AEO material.\nDate signed: May 16, 2025""",
                {
                    "OpinionCluster": {
                        "date_filed": "2025-05-16",
                        "date_filed_is_approximate": False,
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.federal_bankruptcy.bap9": [
            (
                """                                                                                  FILED\n                                                                                   AUG 22 2025\n                          NOT FOR PUBLICATION                                 SUSAN M. SPRAUL, CLERK\n                                                                                 U.S. BKCY. APP. PANEL\n                                                                                 OF THE NINTH CIRCUIT\n\n           UNITED STATES BANKRUPTCY APPELLATE PANEL\n                     OF THE NINTH CIRCUIT\n\n In re:                                              BAP No. OR-24-1134-GBL\n NATALIA ALEKSANDROVNA NEAL,\n             Debtor.                                 Bk. No. 3:22-bk-31714-PCM\n\nSHARON ELIZABETH NEAL,\n             Appellant,\n v.                                                  MEMORANDUM*\n NATALIA ALEKSANDROVNA NEAL,\n             Appellee.\n\n               Appeal from the United States Bankruptcy Court\n                          for the District of Oregon\n               Peter C. McKittrick, Bankruptcy Judge, Presiding\nBefore: GAN, BRAND, and LAFFERTY, Bankruptcy Judges.\n\n                                 INTRODUCTION\nCreditor Sharon Elizabeth Neal (“Sharon”)1 appeals the bankruptcy\n\ncourt’s orders denying her motion to dismiss the chapter 13 2 case of debtor""",
                {
                    "Docket": {
                        "appeal_from_str": "United States Bankruptcy Court for the District of Oregon",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.va": [
            (
                "\nPRESENT: All the Justices\n\nTOLL ROAD INVESTORS PARTNERSHIP II, L.P.\n                                                               OPINION BY\nv. Record No. 250002                                 JUSTICE STEPHEN R. McCULLOUGH\n                                                                July 17, 2025\nSTATE CORPORATION COMMISSION, et al.\n\n\n                     FROM THE STATE CORPORATION COMMISSION\n\n\n       Toll Road Investors Partnership II, L.P. (“TRIP II”), the operator of a toll road in\n\nLoudoun County, appeals from a decision of the State Corporation Commission (“the\n\nCommission”) denying a toll increase. TRIP II contends that the Commission misapplied the\n\nrelevant statutory criteria and, further, that denying it a toll increase would constitute an\n\nuncompensated taking in violation of the United States and Virginia Constitutions. For the\n\nforegoing reasons, we conclude that the decision of the State Corporation Commission should be\n\naffirmed.\n",
                {
                    "Docket": {
                        "appeal_from_str": "State Corporation Commission"
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.utah": [
            (
                "\nThis opinion is subject to revision before final\n                     publication in the Pacific Reporter\n                                2025 UT 17\n\n\n                                   IN THE\n\n      SUPREME COURT OF THE STATE OF UTAH\n\n                         UNIVERSITY OF UTAH,\n                             Appellant,\n                                      v.\n                JOHN TULLIS and AMELIA TULLIS,\n        individually and as parents and natural guardians\n                      of P.T., a minor child,\n                            Appellees.\n\n                           No. 20230672\n                       Heard October 25, 2024\n                         Filed June 5, 2025\n\n                On Appeal of Interlocutory Order\n\n              Third District Court, Salt Lake County\n                  The Honorable Adam T. Mow\n                          No. 190907183\n\n\n                                Attorneys∗:\nCarolyn S. Stevens, Amy F. Sorenson, Cameron J. Cutler, Annika\n L. Jones, Salt Lake City, Derek J. Williams, Millcreek, LaMar F.\n      Jost, Clarissa M. Collier, Denver, Colo., for appellant\n    Christine Durham, Deno Himonas, Sarah Smith, Caitlin\nMcKelvie, Cate Vaden, Charles H. Thronson, Michael A. Worel,\nSalt Lake City, Mark R. Yohalem, Los Angeles, Cal., for appellees\n",
                {
                    "Docket": {
                        "appeal_from_str": "Third District Court, Salt Lake County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Adam T. Mow",
                        "docket_number": "190907183",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.wyo": [
            (
                "\n                 IN THE SUPREME COURT, STATE OF WYOMING\n\n                                            2025 WY 59\n\n                                                                      APRIL TERM, A.D. 2025\n\n                                                                            May 28, 2025\n\n RICK HOLLOWAY and JOHN HOSKIN,\n\n Appellants\n (Plaintiffs),\n\n v.\n                                                                 S-24-0271\n HIDDEN CREEK OUTFITTERS, LLC and\n PARK COUNTY TITLE COMPANY, LLC,\n\n Appellees\n (Defendants).\n\n                        Appeal from the District Court of Park County\n                        The Honorable Bobbi Dean Overfield, Judge\n\nRepresenting Appellants:\n      David Michael Hill and Larry B. Jones, Burg Simpson Eldredge Hersh & Jardine,\n      P.C, Cody, Wyoming. Argument by Mr. Jones.\n\n",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of Park County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Bobbi Dean Overfield"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.dc": [
            (
                "\nNotice: This opinion is subject to formal revision before publication in the Atlantic\nand Maryland Reporters. Users are requested to notify the Clerk of the Court of\nany formal errors so that corrections may be made before the bound volumes go\nto press.\n\n\n               DISTRICT OF COLUMBIA COURT OF APPEALS\n\n                                  No. 23-CV-0977\n\n                      TYROSHI INVESTMENTS, LLC, APPELLANT,\n\n                                          V.\n\n   U.S. BANK, N.A., SUCCESSOR TRUSTEE TO LASALLE BANK, N.A., APPELLEE.\n\n                           Appeal from the Superior Court\n                            of the District of Columbia\n                               (2020-CA-001727-B)\n\n                        (Hon. Robert R. Rigsby, Trial Judge)\n\n(Argued June 12, 2025                                Decided September 11, 2025)\n\n      Ian G. Thomas, with whom Tracy L. Buck was on the brief, for appellant.\n\n      Melissa O. Martinez for appellee.\n",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of the District of Columbia",
                    },
                    "OriginatingCourtInformation": {
                        "docket_number": "2020-CA-001727-B"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.cal": [
            (
                "IN THE SUPREME COURT OF\n               CALIFORNIA\n\n                     TY WHITEHEAD,\n                  Plaintiff and Appellant,\n                              v.\n                   CITY OF OAKLAND,\n                 Defendant and Respondent.\n\n                           S284303\n\n            First Appellate District, Division Three\n                           A164483\n\n               Alameda County Superior Court\n                       RG18896233\n\n\n\n                         May 1, 2025\n\nJustice Evans authored the opinion of the Court, in which\nChief Justice Guerrero and Justices Corrigan, Liu, Kruger,\nGroban, and Jenkins concurred.\n\nJustice Kruger filed a concurring opinion.\n             WHITEHEAD v. CITY OF OAKLAND\n                            S284303\n\n\n               Opinion of the Court by Evans, J.",
                {
                    "Docket": {
                        "appeal_from_str": "First Appellate District, Division Three"
                    },
                    "OriginatingCourtInformation": {
                        "docket_number": "A164483"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp1d": [
            (
                "Filed 8/28/25\n                      CERTIFIED FOR PUBLICATION\n\n       IN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                        FIRST APPELLATE DISTRICT\n\n                                DIVISION TWO\n\n\n THE PEOPLE,\n         Plaintiff and Respondent,\n                                              A168758\n v.\n ROBERT ALLEN MIDELL,                         (San Mateo County Super. Ct.\n                                               No. 20NF012926A)\n         Defendant and Appellant.\n\n\n       Robert Midell, who is Black, seeks reversal of his multiple felony\nconvictions including attempted premediated murder, torture, and assault\nbecause his attorney compared him to an animal, he contends, in violation of\nthe California Racial Justice Act of 2020 (RJA) (Pen. Code, 1 § 745, et seq.).\nBecause the comparisons made here were part of a tactically developed\ndefense theme designed to negate the intent elements of the most serious\noffenses charged, Midell is procedurally barred from now using them as a\nbasis for reversal on appeal. Midell's additional arguments challenging the\ncourt's evidentiary rulings and sentencing are also unpersuasive; thus, we\naffirm the judgment.",
                {
                    "Docket": {
                        "appeal_from_str": "San Mateo County Super. Ct.",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp1d_u": [
            (
                "Filed 11/12/26 P. v. Neal CA1/1\n                  NOT TO BE PUBLISHED IN OFFICIAL REPORTS\nCalifornia Rules of Court, rule 8.1115(a), prohibits courts and parties from citing or relying on opinions not certified for\npublication or ordered published, except as specified by rule 8.1115(b). This opinion has not been certified for publication or\nordered published for purposes of rule 8.1115.\n\n\n          IN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                                      FIRST APPELLATE DISTRICT\n\n                                                   DIVISION ONE\n\n\n THE PEOPLE,\n\n           Plaintiff and Respondent,                                    A173222\n v.\n                                                                        (Contra Costa County Super.\n LARRY DARYL NEAL, JR.,                                                 Ct. Nos. 02-24-00110,\n                                                                        01-24-04721)\n           Defendant and Appellant.\n\n\n\n         After a jury convicted appellant Larry Daryl Neal, Jr. of felony firearm\npossession offenses, the trial court sentenced him to state prison and imposed\nvarious fines and fees. On appeal, and in light of new guidance from the\nCalifornia Supreme Court, the parties agree the case should be remanded to\nallow Neal the opportunity to have the trial court consider his ability to pay\nthe fines and fees. We will reverse those orders, remand the matter for an\nability-to-pay determination, and affirm the balance of the judgment.",
                {},
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp2d": [
            (
                "Filed 7/31/25; Certified for Publication 8/27/25 (order attached)\n\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                       SECOND APPELLATE DISTRICT\n\n                                     DIVISION ONE\n\n\n O.B.,                                                    B339555\n\n          Plaintiff and Appellant,                        (Los Angeles County\n                                                          Super. Ct. No. 21STCV05971)\n          v.\n\n LOS ANGELES UNIFIED\n SCHOOL DISTRICT,\n\n          Defendant and\n          Respondent.\n\n\n      APPEAL from an order of the Superior Court of Los\nAngeles County, John J. Kralik, Judge. Reversed and remanded\nwith directions.\n      Herman Law and Allegra P. Rineer for Plaintiff and\nAppellant.\n      Artiano Shinoff, Paul V. Carelli IV, and Jeffrey P. Wade for\nDefendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp2d_u": [
            (
                "Filed 11/13/26 Underwood v. Hertz Corp. CA2/7\n   NOT TO BE PUBLISHED IN THE OFFICIAL REPORTS\n\nCalifornia Rules of Court, rule 8.1115(a), prohibits courts and parties from citing or relying on opinions\nnot certified for publication or ordered published, except as specified by rule 8.1115(b). This opinion\nhas not been certified for publication or ordered published for purposes of rule 8.1115.\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                         SECOND APPELLATE DISTRICT\n\n                                      DIVISION SEVEN\n\n DONALD UNDERWOOD,                                             B354062\n\n           Plaintiff and Appellant,                            (Los Angeles County\n                                                               Super. Ct.\n           v.                                                  No. 23STCV26175)\n\n HERTZ CORPORATION,\n\n           Defendant and Respondent.\n\n\n      APPEAL from a judgment of the Superior Court of\nLos Angeles County, Gary D. Roberts, Judge. Reversed with\ndirections.\n      Donald Underwood, in pro per., for Plaintiff and Appellant.\n      Kahana & Feld, Shayne L. Wulterin, Mitchell J.\nSteinberger and Mark. P Nelson for Defendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp3d": [
            (
                "Filed 7/31/25; Certified for Publication 8/27/25 (order attached)\n\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                       SECOND APPELLATE DISTRICT\n\n                                     DIVISION ONE\n\n\n O.B.,                                                    B339555\n\n          Plaintiff and Appellant,                        (Los Angeles County\n                                                          Super. Ct. No. 21STCV05971)\n          v.\n\n LOS ANGELES UNIFIED\n SCHOOL DISTRICT,\n\n          Defendant and\n          Respondent.\n\n\n      APPEAL from an order of the Superior Court of Los\nAngeles County, John J. Kralik, Judge. Reversed and remanded\nwith directions.\n      Herman Law and Allegra P. Rineer for Plaintiff and\nAppellant.\n      Artiano Shinoff, Paul V. Carelli IV, and Jeffrey P. Wade for\nDefendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp3d_u": [
            (
                "Filed 11/12/26 P. v. Thornburg CA3\n                                           NOT TO BE PUBLISHED\n\nCalifornia Rules of Court, rule 8.1115(a), prohibits courts and parties from citing or relying on opinions not certified for\npublication or ordered published, except as specified by rule 8.1115(b). This opinion has not been certified for publication\nor ordered published for purposes of rule 8.1115.\n\n\n\n              IN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n                                      THIRD APPELLATE DISTRICT\n                                                         (Butte)\n\n\nTHE PEOPLE,                                                                      C104561\n     Plaintiff and Respondent,\n                                                                                 (Super. Ct. Nos. 22CF00420,\n         v.                                                                      22CF00885, 25CF01500)\n\nJEDEDIAH LEE THORNBURG,\n     Defendant and Appellant.\n\n\n\n         Appointed counsel for defendant Jedediah Lee Thornburg asked this court to\nindependently review the record to determine whether there are any arguable issues on\nappeal. (People v. Wende (1979) 25 Cal.3d 436.) After reviewing the record, we shall\norder corrections to errors in the sentencing minute orders and the abstract of judgment.\nThe judgment is otherwise affirmed.",
                {},
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp4d1": [
            (
                "Filed 7/31/25; Certified for Publication 8/27/25 (order attached)\n\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                       SECOND APPELLATE DISTRICT\n\n                                     DIVISION ONE\n\n\n O.B.,                                                    B339555\n\n          Plaintiff and Appellant,                        (Los Angeles County\n                                                          Super. Ct. No. 21STCV05971)\n          v.\n\n LOS ANGELES UNIFIED\n SCHOOL DISTRICT,\n\n          Defendant and\n          Respondent.\n\n\n      APPEAL from an order of the Superior Court of Los\nAngeles County, John J. Kralik, Judge. Reversed and remanded\nwith directions.\n      Herman Law and Allegra P. Rineer for Plaintiff and\nAppellant.\n      Artiano Shinoff, Paul V. Carelli IV, and Jeffrey P. Wade for\nDefendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp4d1_u": [
            (
                "Filed 11/12/26 P. v. Williams CA4/1\n\n\n                 NOT TO BE PUBLISHED IN OFFICIAL REPORTS\n\n\nCalifornia Rules of Court, rule 8.1115(a), prohibits courts and parties from citing or relying on opinions\nnot certified for publication or ordered published, except as specified by rule 8.1115(b). This opinion\nhas not been certified for publication or ordered published for purposes of rule 8.1115.\n\n\n\n\n             COURT OF APPEAL, FOURTH APPELLATE DISTRICT\n\n                                          DIVISION ONE\n\n                                   STATE OF CALIFORNIA\n\nTHE PEOPLE,                                                  D087241\n\n        Plaintiff and Respondent,                            (Super. Ct. No. SCD304600)\n\n        v.\n\nJOHN TURNER WILLIAMS,\n\n        Defendant and Appellant.\n\n        APPEAL from a judgment of the Superior Court of San Diego County,\nTheodore M. Weathers, Judge. Affirmed.\n        Michelle C. Rogers, under appointment by the Court of Appeal, for\nDefendant and Appellant.\n        No appearance for Plaintiff and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of San Diego County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp4d2": [
            (
                "Filed 7/31/25; Certified for Publication 8/27/25 (order attached)\n\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                       SECOND APPELLATE DISTRICT\n\n                                     DIVISION ONE\n\n\n O.B.,                                                    B339555\n\n          Plaintiff and Appellant,                        (Los Angeles County\n                                                          Super. Ct. No. 21STCV05971)\n          v.\n\n LOS ANGELES UNIFIED\n SCHOOL DISTRICT,\n\n          Defendant and\n          Respondent.\n\n\n      APPEAL from an order of the Superior Court of Los\nAngeles County, John J. Kralik, Judge. Reversed and remanded\nwith directions.\n      Herman Law and Allegra P. Rineer for Plaintiff and\nAppellant.\n      Artiano Shinoff, Paul V. Carelli IV, and Jeffrey P. Wade for\nDefendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp4d2_u": [
            (
                "Filed 11/13/26 In re D.H. CA4/2\n                   NOT TO BE PUBLISHED IN OFFICIAL REPORTS\n\n\nCalifornia Rules of Court, rule 8.1115(a), prohibits courts and parties from citing or relying on opinions\nnot certified for publication or ordered published, except as specified by rule 8.1115(b). This opinion\nhas not been certified for publication or or dered published for purposes of rule 8.1115.\n\n\n\n\n          IN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                              FOURTH APPELLATE DISTRICT\n\n                                          DIVISION TWO\n\n\n\nIn re D.H., a Person Coming Under the\nJuvenile Court Law.\n\nTHE PEOPLE,                                                         E088336\n\n        Plaintiff and Respondent,                                   (Super.Ct.No. DLRI2300165)\n\n        v.                                                          OPINION\n\nD.H.,\n\n        Defendant and Appellant.\n\n\n\n        APPEAL from the Superior Court of Riverside County. Mark E. Petersen, Judge.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Riverside County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp4d3": [
            (
                "Filed 7/31/25; Certified for Publication 8/27/25 (order attached)\n\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                       SECOND APPELLATE DISTRICT\n\n                                     DIVISION ONE\n\n\n O.B.,                                                    B339555\n\n          Plaintiff and Appellant,                        (Los Angeles County\n                                                          Super. Ct. No. 21STCV05971)\n          v.\n\n LOS ANGELES UNIFIED\n SCHOOL DISTRICT,\n\n          Defendant and\n          Respondent.\n\n\n      APPEAL from an order of the Superior Court of Los\nAngeles County, John J. Kralik, Judge. Reversed and remanded\nwith directions.\n      Herman Law and Allegra P. Rineer for Plaintiff and\nAppellant.\n      Artiano Shinoff, Paul V. Carelli IV, and Jeffrey P. Wade for\nDefendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp4d3_u": [
            (
                "Filed 11/12/26 T.G. v. M.D. CA4/3\n\n\n\n\n                 NOT TO BE PUBLISHED IN OFFICIAL REPORTS\n\nCalifornia Rules of Court, rule 8.1115(a), prohibits courts and parties from citing or relying on opinions not certified for\npublication or ordered published, except as specified by rule 8.1115(b). This opinion has not been certified for publication\nor ordered published for purposes of rule 8.1115.\n\n\n         IN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                                  FOURTH APPELLATE DISTRICT\n\n                                               DIVISION THREE\n\n\n T.G.,\n\n       Plaintiff and Respondent,                                        G065713\n\n           v.                                                           (Super. Ct. No. 24P000142)\n\n M.D.,                                                                  OPINION\n\n       Defendants and Appellants.\n\n\n\n                   Appeal from a judgment of the Superior Court of Orange County,\nMary Kreber-Varipapa, Judge. Affirmed.\n                   T.G., in pro. per., for Defendant and Appellant.\n                   M.D., in pro. per., for Plaintiff and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Orange County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp5d": [
            (
                "Filed 7/31/25; Certified for Publication 8/27/25 (order attached)\n\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                       SECOND APPELLATE DISTRICT\n\n                                     DIVISION ONE\n\n\n O.B.,                                                    B339555\n\n          Plaintiff and Appellant,                        (Los Angeles County\n                                                          Super. Ct. No. 21STCV05971)\n          v.\n\n LOS ANGELES UNIFIED\n SCHOOL DISTRICT,\n\n          Defendant and\n          Respondent.\n\n\n      APPEAL from an order of the Superior Court of Los\nAngeles County, John J. Kralik, Judge. Reversed and remanded\nwith directions.\n      Herman Law and Allegra P. Rineer for Plaintiff and\nAppellant.\n      Artiano Shinoff, Paul V. Carelli IV, and Jeffrey P. Wade for\nDefendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp5d_u": [
            (
                "Filed 11/12/26 P. v. Uribe CA5\n\n\n\n\n                NOT TO BE PUBLISHED IN THE OFFICIAL REPORTS\n\nCalifornia Rules of Court, rule 8.1115(a), prohibits courts and parties from citing or relying on opinions\nnot certified for publication or ordered published, except as specified by rule 8.1115(b). This opinion\nhas not been certified for publication or or dered published for purposes of rule 8.1115.\n\n\n\n          IN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n                                 FIFTH APPELLATE DISTRICT\n\nTHE PEOPLE,\n                                                                                F089722\n         Plaintiff and Respondent,\n                                                                    (Super. Ct. No. CF96555873)\n                v.\n\nALFONSO URIBE,                                                                OPINION\n         Defendant and Appellant.\n\n\n\n\n                                            THE COURT*\n         APPEAL from a judgment of the Superior Court of Fresno County. James Kelley,\nJudge.\n         Theresa Osterman Stevenson, under appointment by the Court of Appeal, for\nDefendant and Appellant.\n         Office of the State Attorney General, Sacramento, California, for Plaintiff and\nRespondent.\n                                                -ooOoo-",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Fresno County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp6d": [
            (
                "Filed 7/31/25; Certified for Publication 8/27/25 (order attached)\n\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                       SECOND APPELLATE DISTRICT\n\n                                     DIVISION ONE\n\n\n O.B.,                                                    B339555\n\n          Plaintiff and Appellant,                        (Los Angeles County\n                                                          Super. Ct. No. 21STCV05971)\n          v.\n\n LOS ANGELES UNIFIED\n SCHOOL DISTRICT,\n\n          Defendant and\n          Respondent.\n\n\n      APPEAL from an order of the Superior Court of Los\nAngeles County, John J. Kralik, Judge. Reversed and remanded\nwith directions.\n      Herman Law and Allegra P. Rineer for Plaintiff and\nAppellant.\n      Artiano Shinoff, Paul V. Carelli IV, and Jeffrey P. Wade for\nDefendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp6d_u": [
            (
                "Filed 11/12/26 Velazquez v. Vander-Bend Manufacturing CA6\n                      NOT TO BE PUBLISHED IN OFFICIAL REPORTS\nCalifornia Rules of Court, rule 8.1115(a), prohibits courts and parties from citing or relying on opinions not certified for\npublication or ordered published, except as specified by rule 8.1115(b). This opinion has not been certified for publication\nor ordered published for purposes of rule 8.1115.\n\n\n                  IN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                                       SIXTH APPELLATE DISTRICT\n\n\n LETICIA VALLEJO VELAZQUEZ,                                              H053736\n                                                                         (Santa Clara County\n             Plaintiff and Respondent,                                   Super. Ct. No. 24CV444394)\n\n             v.\n\n VANDER-BEND MANUFACTURING,\n INC.,\n\n             Defendant and Appellant.\n\n         Leticia Vallejo Velazquez sued Vander-Bend Manufacturing, Inc., alleging wage\nand hour violations.1 When Vander-Bend petitioned to compel arbitration, the trial court\ndeclined, reasoning that any arbitration agreement between the parties was\nunconscionable. Because Vallejo did not show any substantive unconscionability in the\nalleged agreement, we will reverse the order and remand for further proceedings.",
                {},
            ),
        ],
        "juriscraper.opinions.united_states.state.calctapp_app_div": [
            (
                "Filed 7/31/25; Certified for Publication 8/27/25 (order attached)\n\n\n\n\nIN THE COURT OF APPEAL OF THE STATE OF CALIFORNIA\n\n                       SECOND APPELLATE DISTRICT\n\n                                     DIVISION ONE\n\n\n O.B.,                                                    B339555\n\n          Plaintiff and Appellant,                        (Los Angeles County\n                                                          Super. Ct. No. 21STCV05971)\n          v.\n\n LOS ANGELES UNIFIED\n SCHOOL DISTRICT,\n\n          Defendant and\n          Respondent.\n\n\n      APPEAL from an order of the Superior Court of Los\nAngeles County, John J. Kralik, Judge. Reversed and remanded\nwith directions.\n      Herman Law and Allegra P. Rineer for Plaintiff and\nAppellant.\n      Artiano Shinoff, Paul V. Carelli IV, and Jeffrey P. Wade for\nDefendant and Respondent.",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of Los Angeles County",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.ariz": [
            (
                "\n                               IN THE\n\n    SUPREME COURT OF THE STATE OF ARIZONA\n\n          IN RE TERMINATION OF PARENTAL RIGHTS AS TO B.W.\n\n\n\n                          No. CV-24-0079-PR\n                          Filed July 17, 2025\n\n\n         Appeal from the Superior Court in Maricopa County\n         The Sigmund G. Popko, Judge Pro Tempore\n                           No. JS520409\n                  REVERSED AND REMANDED\n\n     Memorandum Decision of the Court of Appeals, Division One\n",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court in Maricopa County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Sigmund G. Popko",
                        "docket_number": "JS520409",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.arizctapp_div_1": [
            (
                "\n                               IN THE\n\n    SUPREME COURT OF THE STATE OF ARIZONA\n\n          IN RE TERMINATION OF PARENTAL RIGHTS AS TO B.W.\n\n\n\n                          No. CV-24-0079-PR\n                          Filed July 17, 2025\n\n\n         Appeal from the Superior Court in Maricopa County\n         The Sigmund G. Popko, Judge Pro Tempore\n                           No. JS520409\n                  REVERSED AND REMANDED\n\n     Memorandum Decision of the Court of Appeals, Division One\n",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court in Maricopa County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Sigmund G. Popko",
                        "docket_number": "JS520409",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.arizctapp_div_2": [
            (
                "\n                               IN THE\n\n    SUPREME COURT OF THE STATE OF ARIZONA\n\n          IN RE TERMINATION OF PARENTAL RIGHTS AS TO B.W.\n\n\n\n                          No. CV-24-0079-PR\n                          Filed July 17, 2025\n\n\n         Appeal from the Superior Court in Maricopa County\n         The Sigmund G. Popko, Judge Pro Tempore\n                           No. JS520409\n                  REVERSED AND REMANDED\n\n     Memorandum Decision of the Court of Appeals, Division One\n",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court in Maricopa County"
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Sigmund G. Popko",
                        "docket_number": "JS520409",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.alaska": [
            (
                "NOTICE\n      Memorandum decisions of this court do not create legal precedent. A party wishing to cite\n      such a decision in a brief or at oral argument should review Alaska Appellate Rule 214(d).\n\n\n               THE SUPREME COURT OF THE STATE OF ALASKA\n\n\n TREVOR PAUL FAIRBANKS,                           )\n                                                  )     Supreme Court No. S-19193\n                       Appellant,                 )\n                                                  )     Superior Court No. 3AN-19-05436 CI\n          v.                                      )\n                                                  )     MEMORANDUM OPINION\n CARA EILEEN FOX, f/k/a Cara Fox                  )        AND JUDGMENT*\n Fairbanks,                                       )\n                                                  )     No. 2100 – August 13, 2025\n                       Appellee.                  )\n                                                  )\n\n               Appeal from the Superior Court of the State of Alaska, Third\n               Judicial District, Anchorage, Josie Garton, Judge.\n\n               Appearances: Trevor Paul Fairbanks, pro se, Anchorage,\n               Appellant. Notice of nonparticipation filed by Kara A.\n               Nyquist, Nyquist Law Group, Anchorage, for Appellee.\n\n               Before: Carney, Borghesan, Henderson, and Pate, Justices.\n               [Maassen, Chief Justice, not participating.]",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of the State of Alaska, Third Judicial District",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Josie Garton",
                        "docket_number": "3AN-19-05436 CI",
                    },
                    "OpinionCluster": {
                        "judges": "Carney, Borghesan, Henderson, Pate",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.alaskactapp": [
            (
                "NOTICE\n      Memorandum decisions of this court do not create legal precedent. A party wishing to cite\n      such a decision in a brief or at oral argument should review Alaska Appellate Rule 214(d).\n\n\n               THE SUPREME COURT OF THE STATE OF ALASKA\n\n\n TREVOR PAUL FAIRBANKS,                           )\n                                                  )     Supreme Court No. S-19193\n                       Appellant,                 )\n                                                  )     Superior Court No. 3AN-19-05436 CI\n          v.                                      )\n                                                  )     MEMORANDUM OPINION\n CARA EILEEN FOX, f/k/a Cara Fox                  )        AND JUDGMENT*\n Fairbanks,                                       )\n                                                  )     No. 2100 – August 13, 2025\n                       Appellee.                  )\n                                                  )\n\n               Appeal from the Superior Court of the State of Alaska, Third\n               Judicial District, Anchorage, Josie Garton, Judge.\n\n               Appearances: Trevor Paul Fairbanks, pro se, Anchorage,\n               Appellant. Notice of nonparticipation filed by Kara A.\n               Nyquist, Nyquist Law Group, Anchorage, for Appellee.\n\n               Before: Carney, Borghesan, Henderson, and Pate, Justices.\n               [Maassen, Chief Justice, not participating.]",
                {
                    "Docket": {
                        "appeal_from_str": "Superior Court of the State of Alaska, Third Judicial District",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Josie Garton",
                        "docket_number": "3AN-19-05436 CI",
                    },
                    "OpinionCluster": {
                        "judges": "Carney, Borghesan, Henderson, Pate",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.federal_appellate.ca5": [
            (
                "         United States Court of Appealsfor the Fifth Circuit____________United States Court of AppealsFifth CircuitNo. 25-30051Summary Calendar                                  FILED____________                                August 26, 2025Lyle W. CayceUnited States of America,                                                          ClerkPlaintiff—Appellee,versus Bobby Glenn Wall, Jr.,Defendant—Appellant.______________________________ Appeal from the United States District Court for the Middle District of Louisiana USDC No. 3:24-CR-20-2 ______________________________ Before Jones, Richman, and Duncan, Circuit Judges.Per Curiam: *Bobby Glenn Wall, Jr. pleaded guilty to the distribution of childpornography. He was sentenced above the advisory guidelines to 192 monthsof imprisonment and 15 years of supervised release. Wall challenges thesubstantive reasonableness of his sentence.",
                {
                    "Docket": {
                        "appeal_from_str": "United States District Court for the Middle District of Louisiana",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_appellate.ca7": [
            (
                "                               In the\n\n    United States Court of Appeals\n                 For the Seventh Circuit\n                     ____________________\nNo. 24-2572\nCHRISTOPHER GEORGE PABLE,\n                                                  Plaintiff-Appellant,\n                                and\n\nTIMOTHY A. DUFFY,\n                                                            Appellant,\n\n                                 v.\n\nCHICAGO TRANSIT AUTHORITY\nand CLEVER DEVICES, LTD.,\n                                               Defendants-Appellees.\n                     ____________________\n\n         Appeal from the United States District Court for the\n           Northern District of Illinois, Eastern Division.\n          No. 1:19-cv-07868 — Robert W. Gettleman, Judge.\n                     ____________________\n\n      ARGUED APRIL 16, 2025 — DECIDED JULY 28, 2025\n                ____________________\n\n   Before SYKES, Chief Judge, and ST. EVE and JACKSON-\nAKIWUMI, Circuit Judges.\n   JACKSON-AKIWUMI, Circuit Judge. In this appeal, an attor-\ney and client seek review of the court order sanctioning both\n2                                                 No. 24-2572\n",
                {
                    "Docket": {
                        "appeal_from_str": "United States District Court for the Northern District of Illinois, Eastern Division",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_appellate.ca11_p": [
            (
                "USCA11 Case: 23-12178      Document: 72-1      Date Filed: 05/08/2025   Page: 1 of 17\n\n\n\n\n                                                                [PUBLISH]\n                                      In the\n                 United States Court of Appeals\n                           For the Eleventh Circuit\n\n                            ____________________\n\n                                   No. 23-12178\n                            ____________________\n\n        JEREMY JONES,\n                                                         Plaintiﬀ-Appellant,\n        versus\n        DAVID CEINSKI, JR.,\n        Oﬃcer, in his individual capacity,\n\n\n                                                       Defendant-Appellee.\n\n\n                            ____________________\n\n                  Appeal from the United States District Court\n                       for the Middle District of Florida\n                     D.C. Docket No. 8:22-cv-00231-AAS\n                           ____________________\nUSCA11 Case: 23-12178      Document: 72-1      Date Filed: 05/08/2025     Page: 2 of 17",
                {
                    "Docket": {
                        "appeal_from_str": "United States District Court for the Middle District of Florida",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_appellate.ca11_u": [
            (
                "USCA11 Case: 23-12178      Document: 72-1      Date Filed: 05/08/2025   Page: 1 of 17\n\n\n\n\n                                                                [PUBLISH]\n                                      In the\n                 United States Court of Appeals\n                           For the Eleventh Circuit\n\n                            ____________________\n\n                                   No. 23-12178\n                            ____________________\n\n        JEREMY JONES,\n                                                         Plaintiﬀ-Appellant,\n        versus\n        DAVID CEINSKI, JR.,\n        Oﬃcer, in his individual capacity,\n\n\n                                                       Defendant-Appellee.\n\n\n                            ____________________\n\n                  Appeal from the United States District Court\n                       for the Middle District of Florida\n                     D.C. Docket No. 8:22-cv-00231-AAS\n                           ____________________\nUSCA11 Case: 23-12178      Document: 72-1      Date Filed: 05/08/2025     Page: 2 of 17",
                {
                    "Docket": {
                        "appeal_from_str": "United States District Court for the Middle District of Florida",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_appellate.cadc": [
            (
                "FOR THE DISTRICT OF COLUMBIA CIRCUIT\n\n\n\nArgued March 6, 2025               Decided August 19, 2025\n\n                       No. 24-7077\n\n                   EUGENE HUDSON, JR.,\n                       APPELLANT\n\n                             v.\n\n   AMERICAN FEDERATION OF GOVERNMENT EMPLOYEES,\n                     APPELLEE\n\n\n        Appeal from the United States District Court\n                for the District of Columbia\n                    (No. 1:17-cv-01867)\n\n\n\n    Harold C. Bone II argued the cause for appellant.\nElizabeth Clark Bone and Kimberly S. Estelle entered\nappearances.",
                {
                    "Docket": {
                        "appeal_from_str": "United States District Court for the District of Columbia",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_appellate.cadc_u": [
            (
                "United States Court of Appeals\n                             FOR THE DISTRICT OF COLUMBIA CIRCUIT\n                                      ____________\nNo. 25-5003                                                 September Term, 2024\n                                                                        1:24-cv-02139-UNA\n                                                        Filed On: July 28, 2025\nLori Ann Henriques,\n\n              Appellant\n\n       v.\n\nUnited States Government,\n\n              Appellee\n\n            ON APPEAL FROM THE UNITED STATES DISTRICT COURT\n                     FOR THE DISTRICT OF COLUMBIA\n\n       BEFORE:        Katsas, Rao, and Walker, Circuit Judges\n\n                                     JUDGMENT\n\n        This appeal was considered on the record from the United States District Court\nfor the District of Columbia and on the brief filed by appellant. See Fed. R. App. P.\n34(a)(2); D.C. Cir. Rule 34(j). It is",
                {
                    "Docket": {
                        "appeal_from_str": "United States District Court for the District of Columbia",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_appellate.ca9_u": [
            (
                "NOT FOR PUBLICATION                          FILED\n                    UNITED STATES COURT OF APPEALS                       AUG 22 2025\n                                                                     MOLLY C. DWYER, CLERK\n                                                                       U.S. COURT OF APPEALS\n                            FOR THE NINTH CIRCUIT\n\nGRISEL PALLARES-MEDINA; L. A.                   No. 24-3184\nGUZMAN-PALLARES; G. G. GUZMAN-                  Agency Nos.\nPALLARES,                                       A246-597-420\n                                                A246-597-421\n             Petitioners,\n                                                A246-597-422\n v.\n                                                MEMORANDUM*\nPAMELA BONDI, Attorney General,\n\n             Respondent.\n\n                     On Petition for Review of an Order of the\n                         Board of Immigration Appeals\n\n                            Submitted August 13, 2025**\n                               Seattle, Washington\n\nBefore: HAWKINS, McKEOWN, and WARDLAW, Circuit Judges.",
                {
                    "Docket": {
                        "appeal_from_str": "Board of Immigration Appeals",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_appellate.ca9_p": [
            (
                "FILED\n                    UNITED STATES COURT OF APPEALS                       AUG 22 2025\n                                                                     MOLLY C. DWYER, CLERK\n                                                                       U.S. COURT OF APPEALS\n                            FOR THE NINTH CIRCUIT\n\nGRISEL PALLARES-MEDINA; L. A.                   No. 24-3184\nGUZMAN-PALLARES; G. G. GUZMAN-                  Agency Nos.\nPALLARES,                                       A246-597-420\n                                                A246-597-421\n             Petitioners,\n                                                A246-597-422\n v.\n                                                MEMORANDUM*\nPAMELA BONDI, Attorney General,\n\n             Respondent.\n\n                     On Petition for Review of an Order of the\n                         Board of Immigration Appeals\n\n                            Submitted August 13, 2025**\n                               Seattle, Washington\n\nBefore: HAWKINS, McKEOWN, and WARDLAW, Circuit Judges.",
                {
                    "Docket": {
                        "appeal_from_str": "Board of Immigration Appeals",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.federal_appellate.cafc": [
            (
                "Case: 24-1479    Document: 50     Page: 1   Filed: 08/26/2025\n\n\n\n\n           NOTE: This order is nonprecedential.\n\n\n   United States Court of Appeals\n       for the Federal Circuit\n                  ______________________\n\n           PHILIPS NORTH AMERICA, LLC,\n                  Plaintiff-Appellant\n\n                             v.\n\n                      FITBIT LLC,\n                        Defendant\n                  ______________________\n\n                        2024-1479\n                  ______________________\n\n     Appeal from the United States District Court for the\n District of Massachusetts in No. 1:19-cv-11586-FDS, Judge\n F. Dennis Saylor, IV.\n                  ______________________\n\n                      ON MOTION\n                  ______________________\n\n                        ORDER\n     Upon consideration of ECF No. 49, which the court con-\n strues as a motion to dismiss the appeal under Federal\n Rule of Appellate Procedure 42(b),\nCase: 24-1479    Document: 50     Page: 2    Filed: 08/26/2025",
                {
                    "Docket": {
                        "appeal_from_str": "United States District Court for the District of Massachusetts",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.delaware": [
            (
                "\n            IN THE SUPREME COURT OF THE STATE OF DELAWARE\n\n    IN THE MATTER OF ROLF D.                    §\n    BREWSTER, a person with a                   §\n    disability,1                                § No. 254, 2025\n                                                §\n                                                § Court Below—Court of Chancery\n                                                § of the State of Delaware\n                                                §\n                                                § C.M. No. CM20694-N\n                                                §\n\n                                Submitted: July 25, 2025\n                                Decided:   August 8, 2025\n\nBefore VALIHURA, TRAYNOR, and LEGROW, Justices.\n\n                                             ORDER\n\n          After consideration of the notice to show cause and the responses, it appears\n\nto the Court that:\n\n          (1)    On September 24, 2024, Christiana Care Health Systems filed a petition\n\nin the Court of Chancery seeking appointment of a guardian of the person and\n\nproperty of “Rolf D. Brewster” under Title 12, Chapter 39 of the Delaware Code.\n\nThe court appointed an attorney ad litem for Brewster. Brewster’s wife (“Wife”)\n\nobjected to the petition.\n",
                {
                    "Docket": {
                        "appeal_from_str": "Court of Chancery of the State of Delaware",
                    },
                    "OriginatingCourtInformation": {
                        "docket_number": "CM20694-N"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.idaho_civil": [
            (
                "\n           ACADEMY ASSOCIATION, INC.,          )\na North Carolina corporation; and   )\nSPOKANE TEACHERS CREDIT             )\nUNION, a Washington credit union,   )\n                                    )\n       Defendants.                  )\n____________________________________)\n\n\n      Appeal from the District Court of the First Judicial District of the State of Idaho,\n      Bonner County. Lamont C. Berecz, District Judge.\n\n      The district court’s judgment is affirmed.\n\n      Condon Tobin Sladek Thornton Nerenberg, PLLC, Dallas, TX and Parsons Behle &\n      Latimer, Boise, attorneys for Appellant, Global Growth Holdings, Inc. Jared T.S.\n      Pace submitted argument on the briefs.\n\n      Givens Pursley, LLP, Boise, attorneys for Respondent, Erie Properties, LLC.\n      Morgan D. Goodin submitted argument on the briefs.\n",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of the First Judicial District of the State of Idaho, Bonner County",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Lamont C. Berecz"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.idaho_criminal": [
            (
                "\n           ACADEMY ASSOCIATION, INC.,          )\na North Carolina corporation; and   )\nSPOKANE TEACHERS CREDIT             )\nUNION, a Washington credit union,   )\n                                    )\n       Defendants.                  )\n____________________________________)\n\n\n      Appeal from the District Court of the First Judicial District of the State of Idaho,\n      Bonner County. Lamont C. Berecz, District Judge.\n\n      The district court’s judgment is affirmed.\n\n      Condon Tobin Sladek Thornton Nerenberg, PLLC, Dallas, TX and Parsons Behle &\n      Latimer, Boise, attorneys for Appellant, Global Growth Holdings, Inc. Jared T.S.\n      Pace submitted argument on the briefs.\n\n      Givens Pursley, LLP, Boise, attorneys for Respondent, Erie Properties, LLC.\n      Morgan D. Goodin submitted argument on the briefs.\n",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of the First Judicial District of the State of Idaho, Bonner County",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Lamont C. Berecz"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.idahoctapp_civil": [
            (
                "\n           ACADEMY ASSOCIATION, INC.,          )\na North Carolina corporation; and   )\nSPOKANE TEACHERS CREDIT             )\nUNION, a Washington credit union,   )\n                                    )\n       Defendants.                  )\n____________________________________)\n\n\n      Appeal from the District Court of the First Judicial District of the State of Idaho,\n      Bonner County. Lamont C. Berecz, District Judge.\n\n      The district court’s judgment is affirmed.\n\n      Condon Tobin Sladek Thornton Nerenberg, PLLC, Dallas, TX and Parsons Behle &\n      Latimer, Boise, attorneys for Appellant, Global Growth Holdings, Inc. Jared T.S.\n      Pace submitted argument on the briefs.\n\n      Givens Pursley, LLP, Boise, attorneys for Respondent, Erie Properties, LLC.\n      Morgan D. Goodin submitted argument on the briefs.\n",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of the First Judicial District of the State of Idaho, Bonner County",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Lamont C. Berecz"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.idahoctapp_criminal": [
            (
                "\n           ACADEMY ASSOCIATION, INC.,          )\na North Carolina corporation; and   )\nSPOKANE TEACHERS CREDIT             )\nUNION, a Washington credit union,   )\n                                    )\n       Defendants.                  )\n____________________________________)\n\n\n      Appeal from the District Court of the First Judicial District of the State of Idaho,\n      Bonner County. Lamont C. Berecz, District Judge.\n\n      The district court’s judgment is affirmed.\n\n      Condon Tobin Sladek Thornton Nerenberg, PLLC, Dallas, TX and Parsons Behle &\n      Latimer, Boise, attorneys for Appellant, Global Growth Holdings, Inc. Jared T.S.\n      Pace submitted argument on the briefs.\n\n      Givens Pursley, LLP, Boise, attorneys for Respondent, Erie Properties, LLC.\n      Morgan D. Goodin submitted argument on the briefs.\n",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of the First Judicial District of the State of Idaho, Bonner County",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Lamont C. Berecz"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.idahoctapp_u": [
            (
                "\n           ACADEMY ASSOCIATION, INC.,          )\na North Carolina corporation; and   )\nSPOKANE TEACHERS CREDIT             )\nUNION, a Washington credit union,   )\n                                    )\n       Defendants.                  )\n____________________________________)\n\n\n      Appeal from the District Court of the First Judicial District of the State of Idaho,\n      Bonner County. Lamont C. Berecz, District Judge.\n\n      The district court’s judgment is affirmed.\n\n      Condon Tobin Sladek Thornton Nerenberg, PLLC, Dallas, TX and Parsons Behle &\n      Latimer, Boise, attorneys for Appellant, Global Growth Holdings, Inc. Jared T.S.\n      Pace submitted argument on the briefs.\n\n      Givens Pursley, LLP, Boise, attorneys for Respondent, Erie Properties, LLC.\n      Morgan D. Goodin submitted argument on the briefs.\n",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of the First Judicial District of the State of Idaho, Bonner County",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Lamont C. Berecz"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.idahoctapp_u_per_curiam": [
            (
                "\n           ACADEMY ASSOCIATION, INC.,          )\na North Carolina corporation; and   )\nSPOKANE TEACHERS CREDIT             )\nUNION, a Washington credit union,   )\n                                    )\n       Defendants.                  )\n____________________________________)\n\n\n      Appeal from the District Court of the First Judicial District of the State of Idaho,\n      Bonner County. Lamont C. Berecz, District Judge.\n\n      The district court’s judgment is affirmed.\n",
                {
                    "Docket": {
                        "appeal_from_str": "District Court of the First Judicial District of the State of Idaho, Bonner County",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Lamont C. Berecz"
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.iowa": [
            (
                "                          In the Iowa Supreme Court\n\n                                     No. 23–1122\n\n              Submitted September 11, 2024—Filed October 11, 2024\n                             Amended April 17, 2025\n\n                                    State of Iowa,\n\n                                       Appellee,\n\n                                          vs.\n\n                           Willard Noble Chaiden Miller,\n\n                                      Appellant.\n\n\n         Appeal from the Iowa District Court for Jefferson County, Shawn Showers,\n\njudge.\n\n         A defendant convicted of first-degree murder as a juvenile appeals his\n\nsentence of life imprisonment with the possibility of parole after serving\n\nthirty-five years. Affirmed.\n\n         Christensen, C.J., delivered the opinion of the court, in which all justices\n\njoined.",
                {
                    "Docket": {
                        "appeal_from_str": "Iowa District Court for Jefferson County",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Shawn Showers"
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.iowactapp": [
            (
                "                          In the Iowa Supreme Court\n\n                                     No. 23–1122\n\n              Submitted September 11, 2024—Filed October 11, 2024\n                             Amended April 17, 2025\n\n                                    State of Iowa,\n\n                                       Appellee,\n\n                                          vs.\n\n                           Willard Noble Chaiden Miller,\n\n                                      Appellant.\n\n\n         Appeal from the Iowa District Court for Jefferson County, Shawn Showers,\n\njudge.\n\n         A defendant convicted of first-degree murder as a juvenile appeals his\n\nsentence of life imprisonment with the possibility of parole after serving\n\nthirty-five years. Affirmed.\n\n         Christensen, C.J., delivered the opinion of the court, in which all justices\n\njoined.",
                {
                    "Docket": {
                        "appeal_from_str": "Iowa District Court for Jefferson County",
                    },
                    "OriginatingCourtInformation": {
                        "assigned_to_str": "Shawn Showers"
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.ky": [
            (
                "\n                                                   RENDERED: JUNE 20, 2025\n                                                             TO BE PUBLISHED\n\n\n                Supreme Court of Kentucky\n                                 2023-SC-0124-MR\n\n\nEARL K.JOHNSON                                                          APPELLANT\n\n\n                 ON APPEAL FROM LOGAN CIRCUIT COURT\nV.HONORABLE JOE W.HENDRICKS, JR., JUDGE\n                            NO.19-CR-00158\n\n\nCOMMONWEALTH OF KENTUCKY                                                   APPELLEE\n\n\n\n              OPINION OF THE COURT BY JUSTICE THOMPSON\n\n       AFFIRMING IN PART, REVERSING IN PART, AND REMANDING\n\n      Earl K.Johnson was convicted after a jury trial on four counts of\n",
                {
                    "Docket": {
                        "appeal_from_str": "Logan Circuit Court",
                    },
                    "OriginatingCourtInformation": {
                        "docket_number": "19-CR-00158"
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.kyctapp": [
            (
                "\n                                                   RENDERED: JUNE 20, 2025\n                                                             TO BE PUBLISHED\n\n\n                Supreme Court of Kentucky\n                                 2023-SC-0124-MR\n\n\nEARL K.JOHNSON                                                          APPELLANT\n\n\n                 ON APPEAL FROM LOGAN CIRCUIT COURT\nV.HONORABLE JOE W.HENDRICKS, JR., JUDGE\n                            NO.19-CR-00158\n\n\nCOMMONWEALTH OF KENTUCKY                                                   APPELLEE\n\n\n\n              OPINION OF THE COURT BY JUSTICE THOMPSON\n\n       AFFIRMING IN PART, REVERSING IN PART, AND REMANDING\n\n      Earl K.Johnson was convicted after a jury trial on four counts of\n",
                {
                    "Docket": {
                        "appeal_from_str": "Logan Circuit Court",
                    },
                    "OriginatingCourtInformation": {
                        "docket_number": "19-CR-00158"
                    },
                },
            )
        ],
        "juriscraper.opinions.united_states.state.la": [
            (
                "\nFOR IMMEDIATE NEWS RELEASE                                                       NEWS RELEASE #031\n\n\nFROM: CLERK OF SUPREME COURT OF LOUISIANA\n\n\nThe Opinions handed down on the 27th day of June, 2025 are as follows:\n\nBY Hughes, J.:\n\n 2024-C-00676             KELLY O. ORGERON VS. EDWARD J. ORGERON, JR. (Parish of St.\n                          Tammany)\n\n                          JUDGMENT IN FAVOR OF DEFENDANT REVERSED; JUDGMENT\n                          RENDERED IN FAVOR OF PLAINTIFF. SEE OPINION.\n\n                          Retired Judge John Conery, appointed Justice ad hoc, sitting for Chief\n                          Justice Weimer, recused.\n\n                          Retired Judge E. Joseph Bleich, appointed Justice ad hoc, sitting for Justice\n                          Crain, recused.\n\n                          Retired Judge Martin E. Coady, appointed Justice ad hoc, sitting for Justice\n                          Guidry, recused.\n\n                          McCallum, J., dissents and assigns reasons.\n                          Cole, J., dissents for the reasons assigned by Justice McCallum.\n                          Bleich, A.H.J., additionally concurs and assigns reasons.\n SUPREME COURT OF LOUISIANA\n\n                                    NUMBER 2024-C-00676\n\n                                     KELLY O.ORGERON\n\n                                              VERSUS\n\n                                 EDWARD J.ORGERON, JR.\n\n\n              On Writ of Certiorari to the Court of Appeal, First Circuit, \n                               Parish of St.Tammany\n\n\nHUGHES, J.* \n\n          The plaintiff / ex-wife in this case contends the lower courts erred in failing to\n\naward her a community property share of the $16, 949, 000 in “liquidated damages”\n\npaid to her defendant / ex-husband, upon the termination of his employment as a\n",
                {
                    "Docket": {
                        "appeal_from_str": "Court of Appeal, First Circuit, Parish of St.Tammany",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.nj": [
            (
                "\n                                       3\n                SUPREME COURT OF NEW JERSEY\n              A-1 September Term 2024\n                       089673\n\n\n                        M.A., \n\n                Plaintiff-Respondent, \n\n                          v.\n\n                       J.H.M., \n\n                Defendant-Appellant.\n\n         On appeal from the Superior Court, \n                Appellate Division.\n\n       Argued                      Decided\n   January 7, 2025               May 27, 2025",
                {
                    "Docket": {
                        "appeal_from_str": "New Jersey Superior Court",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.njsuperctappdiv_p": [
            (
                "\n                                       3\n                SUPREME COURT OF NEW JERSEY\n              A-1 September Term 2024\n                       089673\n\n\n                        M.A., \n\n                Plaintiff-Respondent, \n\n                          v.\n\n                       J.H.M., \n\n                Defendant-Appellant.\n\n         On appeal from the Superior Court, \n                Appellate Division.\n\n       Argued                      Decided\n   January 7, 2025               May 27, 2025",
                {
                    "Docket": {
                        "appeal_from_str": "New Jersey Superior Court",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.njsuperctappdiv_u": [
            (
                "\n                                       3\n                SUPREME COURT OF NEW JERSEY\n              A-1 September Term 2024\n                       089673\n\n\n                        M.A., \n\n                Plaintiff-Respondent, \n\n                          v.\n\n                       J.H.M., \n\n                Defendant-Appellant.\n\n         On appeal from the Superior Court, \n                Appellate Division.\n\n       Argued                      Decided\n   January 7, 2025               May 27, 2025",
                {
                    "Docket": {
                        "appeal_from_str": "New Jersey Superior Court",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.attorney_general.arkag": [
            # Verbatim Doctor header/closing excerpts from real opinions.
            # Omitted body text separates excerpts with blank lines.
            # https://opinionstorage.blob.core.windows.net/opinions/2012-001.pdf
            (
                "STATE OF ARKANSAS\n\nTHE ATTORNEY GENERAL\nDustin McDANIEL\n\nOpinion No. 2012-001\n\nJanuary 12, 2012\n\nMr. Jeff C. Harper, City Attorney\nCity of Springdale\n\n201 North Spring Street\n\nPost Office Box 1208\n\nSpringdale, Arkansas 72765\n\nDear Mr. Harper:\n\nYou have requested my opinion regarding the Arkansas Freedom of Information\nAct (“FOIA”). The basis for your request is A.C.A. § 25-19-105(c)(3)(B)(@) (Supp.\n2011), which authorizes the custodian, requester, or the subject of personnel or\nemployee evaluati\n\nr identities, whether these records are released as personnel records\nor as mere public records.”\n\nDeputy Attorney General Elisabeth A. Walker prepared the foregoing opinion,\nwhich I hereby approve.\n\nSincerely,\n\nDUSTIN MCDANIEL\nAttorney General\n\nDM/EA W:cyh\n\n23 The Arkansas Supreme Court has recognized that the constitutional right of privacy can supersede the\nspecific disclosure requirements of the FOIA, at least with regard to the release of documents containing\nconstitutionally protectable information. McCambridge v. City of Little Rock, 298 Ark. 219, 766 S.W.2d\n909 (1989). For a discussion of this issue, see generally Op. Att’y Gen. 2003-015.\n",
                {
                    "OpinionCluster": {
                        "judges": "DUSTIN McDANIEL, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2012-150.pdf
            (
                "STATE OF ARKANSAS\n\nTHE ATTORNEY GENERAL\nDusTIn McDANIEL\n\nOpinion No. 2012-150\n\nApril 26, 2013\n\nThe Honorable Sue Madison\n\nState Senator\n\n573 Rock Cliff Road\n\nFayetteville, Arkansas 72701-3809\n\nDear Senator Madison:\n\nYou have requested my opinion concerning certain debts that the Higher\nEducation Subcommittee of the Legislative Council determined were owed to\nsome state institutions of higher education this past biennium. You identify the\ndebts at issue as ones owed by local businesses whose empl\n\non purposes. The foregoing should,\nhowever, offer some general guidance in addressing the matter.\n\nDeputy Attorney General Elisabeth A. Walker prepared the foregoing opinion,\nwhich I hereby approve.\n\nSincerely,\n64h“\nDUSTIN MCDANIEL\n\nAttorney General\n\nDM/EA W:cyh\n\n2 See Tex. Op. Att'y Gen. DM-382, supra n. 3 (finding “no precedent for the construction of a credit\nclause as meaning that a state or a political subdivision lends its credit when it merely extends credit to\nanother,”)\n\n'3 Cortez v. Independence County, 287 Ark. 279, 283, 698 S.W.2d 291 (1985) (citing Turner v. Woodruff,\n286 Ark. 66, 689 S.W.2d 527 (1985)).\n",
                {
                    "OpinionCluster": {
                        "judges": "DUSTIN McDANIEL, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2013-001.pdf
            (
                "ke.\n\nAssistant Attorney General Jack Druff prepared the foregoing opinion, which I\nhereby approve.\n\nSincerely,\n\nCEE “eA,\n\nAttorney General\nDM/JHD:cyh\n\nEnclosure\n\fATTORNEY GENERAL OF ARKANSAS\nMark Pryor\n\nOpinion No. 2000-007\n\nFebruary 9, 2000\n\nThe Honorable Bill Gwatney\nState Senator\n\nP.O. Box 156\n\nJacksonville, AR 72076-0156\n\nDear Senator Gwatney:\n\nI am writing in response to your request for my opinion on \n\nne.\n\nAssistant Attorney General Jack Druff prepared the foregoing opinion, which I\nhereby approve.\n\nSincerely,\nMARK PRYOR\nAttorney General\n\nMP/JHD:cyh\n",
                {},
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2013-149.pdf
            (
                "al constitution.*\n\nAssistant Attorney General J. M. Barker prepared this opinion, which I approve.\n\nSincerely\n\nDUSTIN Me\nAttorney General\n\nDM:JMB/cyh\n\nEnclosure\n\n° See Op. Att’y Gen. 95-322 and cases cited therein; see also Bates v. Mickles, 309 Ark, 551832 S.W.2d\n225 (1992).\n\n” See Op. Att’y Gen, 88-199.\n\n® My predecessor did not expressly consider an equal protection claim under the Arkansas constitution",
                {},
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2014-137.pdf
            (
                '                                STATE OF ARKANSAS\n                                 THE ATTORNEY GENERAL\n                                    LESLIE RUTLEDGE\n\nOpinion No. 2014-137\n\nMarch 17, 2015\n\nThe Honorable Leon Johnson\nCircuit Judge\nSixth Judicial District, First Division\n401 West Markham Street, Room 420\nLittle Rock, Arkansas 72201\n\nDear Judge Johnson,\n\nYou have asked for an opinion on how the Arkansas Freedom of Information Act\n(FOIA) applies to data stored on the disaster recovery system (\n\n not "kept." But if a court took the second line of\nreasoning, then the answer to this question would be "yes."\n\nAssistant Attorney General Ryan Owsley prepared this opinion, which I hereby\napprove.\n\nSincerely,\n\n\n\nAttorney General\n\nLR/RO:cyh\n\f',
                {},
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2015-141.pdf
            (
                "                                STATE OF ARKANSAS\n                                ATTORNEY GENERAL\n                                 LESLIE RUTLEDGE\n\nOpinion No. 2015-141\n\nJune 6, 2016\n\nThe Honorable R. Trevor Drown\nState Representative\nP. 0. Box 1182\nDover, AR 72837-1182\n\nDear Representative Drown:\n\nYou have requested my opinion on the following question:\n\n       Did [the City of] Fairfield Bay violate Arkansas law by awarding\n       volunteer EMS members a $25 gift card service recognition awar\n\nibit the gift cards, then in my\nopinion the public purpose doctrine would be satisfied in this case. It is my hope\nthat the foregoing will be of assistance in guiding the legal and factual analysis.\n\nSincerely,\n\n             /<\nLESLIE RUTLED ,......________j\nAttorney General\n\f",
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2015-094.pdf
            (
                "                                           STATE OF ARKANSAS\n                                            THE A TIORNEY GENERAL\n                                                LESLIE RUTLEDGE\n\n\nOpinion No. 2015-094\n\nAugust 17, 2015\n\nThe Honorable Mark Martin\nSecretary of State\n500 Woodlane Street\nState Capitol, Room 256\nLittle Rock, Arkansas 72201-1094\n\nDear Mr. Martin:\n\nThis is in response to your request for my opm10n on the effective date of\nlegislation passed during the First Extraordinary Se\n\n//www.ag.state.ar.us/\n\fThe Honorable Mark Martin\nSecretary of State\nOpinion No. 2015-094\nPage 2\n\n\n\nDeputy Attorney General Elisabeth A. Walker prepared the foregoing opinion,\nwhich I hereby approve.\n\nSincerely,\n\n\n~~\nAttorney General\n\nLR/EAW:cyh\n\f",
                {},
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2016-128.pdf
            (
                "                                   STATE OF ARKANSAS\n                                   ATTORNEY GENERAL\n                                    LESLIE RUTLEDGE\n\nOpinion No. 2016-128\n\nApril 25, 2017\n\nThe Honorable Uvalde Lindsey\nState Senator\n2257 East Gentle Oaks Lane\nFayetteville, AR 72703-6142\n\nDear Senator Lindsey:\n\nThis is in response to your request for an opinion on copier leases held by county\ngovernments. Your correspondence states that it is your understanding that a\ncounty in Arkansas has\n\nly determine whether a specific agreement would meet\n       Amendment 78's definition of a short-term financing obligation. Such scrutiny is\n       beyond the scope of an Attorney General's opinion.\n\n       Sincerely,\nc::=   LESLIE\n             \"?:>~\n                RUT~E~~\n       Attorney General\n\f",
                {},
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2017-068.pdf
            (
                "                                   STATE OF ARKA NSAS\n                                   ATTOR N EY GE N ERA L\n                                    LES LI E RU T LEDGE\n\nOpinion No. 2017-068\n\nJune 7, 2017\n\nMary L. Berry, BQC Officer\nTrue Grass Ballot Question Committee\nPost Office Box 511\nSummit, AR 72677\n\nDear Ms. Berry:\n\nI am writing in response to your request for certification, pursuant to Ark. Code\nAnn. § 7-9-107 (Supp. 2015), of the popular name and ballot title for a proposed\ninitiated meas\n\nesubmit your proposed act along with a\nproposed popular name and ballot title at your convenience.\n\nSincerely,\n\n~/~\nLESLIE RUTLE\nAttorney General\n\nEnclosure\n\n\n\n\n21\n     Ark. Code Ann.§ 7-9-107(c).\n\fTHE ARKANSAS ADULT RECREATION OF MARIJUANA AMENDMENT\n\n(Popular Name)\n\n\n\n\n(Ballot Title)\n\n\n\n\nAN AMENDMENT TO THE ARKANSAS CONSTITUTION CONCERNING THE CANNABIS PLANT,\nPROVIDING THAT THE CULTIVATION, PRODUCTION, DIS",
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2017-114.pdf
            (
                '                                  STATE OF ARKAN SAS\n                                  ATTORNEY GENERAL\n                                   LESLIE RUTLEDG E\n\nOpinion No. 2017-114\n\nAugust 14, 2018\n\nThe Honorable Mike Holcomb\nState Representative\n9108 Sulphur Springs Road\nPine Bluff, AR 71603-0904\n\nDear Representative Holcomb:\n\nThis is in response to your request for an opinion on whether certain positions in\nState and local government would be considered civil offices under Arkansas\nConstitution A\n\n to borrow money, 25 and to issue bonds, 26 among\nother various powers. Thus it is my opinion that RDA commissioners likely hold\na civil office under Article 5, section 10 and Article 7, section 53.\n\nSincerely,\n\n ~::~~-=;;=>_ <. //~"fo\nLESLIE RUTLEDGE\nAttorney General\n\n19\n     Ark. Code Ann. § 14-188-101 et seq. (Rep I. 1998).\n\n20\n     Id. at§ 14-188-109.\n21\n     Id. at§ 14-188-104(a)(2).\n22\n     Id. at§ 14-188-105(a)(2)(A).\n23\n     Id. at§ 14-188-105(c)(4).\n24\n     Ark. Code Ann.§ 14-188-109(l)(A).\n\n25\n     Id. at§ 14-188-109(2)(A).\n26\n     Id. at§ 14-188-1 lO(a)(l)(A).\n\f',
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2018-081.pdf
            (
                "Opinion No. 2018-081\n\nJuly 5, 2019\n\nThe Honorable Mary Bentley\nState Representative\n142 Shady Lane\nPerryville, AR 72126-8103\n\nDear Representative Bentley:\n\nThis is in response to your request for an opinion on the financing of emergency\nservices. You have posed the following two questions:\n\n       1) May a city or county impose a fee on residents in order to\n          provide emergency medical services under the Ambulance\n          Licensing Act, Arkansas Code Annotated § 14-266-105, or under\n  \n\nInterlocal Cooperation\nAgreement to jointly fund emergency medical services. But each party to the\nagreement must have the power to independently undertake whatever method of\nfunding is agreed upon.\n\nSincerely,\n\n\n\nLESLIE RUTLEDGE\nAttorney General\n\n\n\n\n15\n  See, e.g., Op. Att’y Gen. 2006-174 (addressing an agreement captioned “Interlocal Agreement\nfor Emergency Medical Services” between the Conway County Intergovernmental Cooperation-\nCouncil and Med-Tech. EMS of County County).\n16\n     Ark. Code Ann. § 25-20-103(1) (Supp. 2017) (defining “public agency”).\n17\n     Ark. Code Ann. § 25-20-104(b) (Repl. 2014).\n18\n     Id. at § 25-20-104(a) (emphasis added).\n\f",
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2019-070.pdf
            (
                "                                        STATE OF ARKANSAS\n                                         THE ArrotmEv GENEllAL\n                                            LESLIE RUTLEDGE\n\nOpinion No. 2019-070\n\nOctober 22, 2020\n\nThe Honorable LeAnne Burch\nState Representative\nP. 0. Box 222\nMonticello, AR 71657-0222\n\nDear Representative Burch:\n\nThis is in response to your request for an opinion on the following questions\nconcerning a multi-county corrections facility intended to house county and state\np\n\n\n\n\n\nThis provision may be responsive to your question, depending upon the particular\ncontract at issue. I cannot respond further, however, absent more information\nconcerning the referenced contract.\n\nSincerely,\n\n.=:   ~~:;J~       L.   //i>...£.-p\nLESLIE RUTLEDGE\nAttorney General\n\f",
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2020-054.pdf
            (
                "                                     STATE OF ARKANSAS\n                                     ATTORNEY GENERAL\n                                      LES LI E RUTLEDGE\n\nOpinion No. 2020-054\n\nAugust 4, 2021\n\nThe Honorable Mark Johnson\nState Senator\nP. 0. Box 241022\nLittle Rock, AR 72223\n\nDear Senator Johnson:\n\nThis is in response to your request for an opm1on on a number of questions\nconcerning elections, campaign activities, the powers of the county judge, the\nArkansas Freedom oflnformation Act, an\n\non\noffices, such as those discussed in my response to Questions 5 and 6. But generally\nspeaking, the commission would have a right to access its own offices in order to\nperform its statutory duties.\n\nSincerely,\n\n~:~---~- .<. //?11:'\nLESLIE RUTLEDGE\nAttorney General\n\f",
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2021-082.pdf
            (
                "Ra\n\nSTATE OF ARKANSAS\nTHE ATTORNEY GENERAL\nLESUE RUTLEDGE\n\nOpinion No. 2021-082\n\nAugust 4, 2022\n\nThe Honorable John Payton\nState Representative\n\nP. O. Box 181\n\nWilbur, AR 72179-0181\n\nDear Representative Payton:\n\nThis is in response to your request for an opinion from this office concerning the\nArkansas Unfair Practices Act, codified at Ark. Code Ann. § 4-75-201, et seq. (Repl.\n2011 and Supp. 2021), as it relates to pharmacy benefits managers, pharmaceutical\nmanufacturers, and insulin rebates. In\n\nat are pending before the\ncourts for resolution.’ I regret that I cannot be of assistance in this matter. Please\ndo not hesitate to contact me if I may be of future assistance in some other respect.\n\nSincerely,\n\nSe Kotla\n\nLESLIE RUTLEDGE\nAttorney General\n\n2 See, e.g., Ops. Att’y Gen, 2016-027, 2015-140 (and opinions cited therein).\n\n",
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2022-038.pdf
            (
                "STATE OF ARKANSAS\nATTORNEY GENERAL\nLESLIE RUTLEDGE\n\nOpinion No. 2022-038\n\nDecember 20, 2022\n\nThe Honorable Clint Penzo\nState Representative\n\nP.O. Box 7988\n\nSpringdale, AR 72762\n\nDear Representative Penzo:\nThis is in response to your request for an opinion on the following question:\n\nDoes Ark. Code Ann. § 14-42-106, or any other applicable statute,\nrequire an appointed member of the city council to execute and file a\nduplicate oath of office in the same fashion as a state officer who is\ncommissio\n\n filing of the oath. And there is no provision in the Arkansas Code directing a\ncity council member to execute and file a duplicate oath of office.’\n\nThe answer to your question, therefore, is “no.”\n\nSincerely,\n\naoe\n\nLESLIE RUTLEDGE\nAttorney General\n\n1 Ark. Code Ann. § 14-42-106(a) (Supp. 2021) (“All officers elected or appointed in any\nmunicipal corporation shall take the oath or affirmation prescribed for officers by the Arkansas\nConstitution.”).\n\n2 Id. at § 14-42-106(d) (“The council members shall have the power to declare the office of any\nelected or appointed person vacant who shall fail to take the oath of office or give the bond\nrequired in this section within ten (10) days of the first day of January after his or her election or\nwithin ten (10) days after he or she has been notified of his or her appointment.”). See also Op.\nAtt’y Gen. 2013-017.\n\n3 Compare Ark. Code Ann. § 14-42-106 (containing no duplicate oath requirement) with Ark.\nCode Ann. § 7-4-102(b) (Supp. 2021) (requiring the county clerk to notify newly selected county\nelection board members of the oath requirement and providing that “[t]he oath shall be filed in the\noffice of the county clerk and the county clerk shall forward a duplicate to the Secretary of\nState.”).\n\n",
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2022-039.pdf
            (
                '                                     STATE OF ARKANSAS\n                                     ATTO RNEY GENERAL\n                                      LES LIE RUTL EDGE\n\nOpinion No. 2022-039\n\nNovember 7, 2022\n\nLauren Ballard, Esq.\nDept. of Transformation & Shared Services\n501 Woodlane Street, Suite 201\nLittle Rock, AR 72201\n\nDear Ms. Ballard:\n\nYou have requested my opinion regarding the Arkansas Freedom of Information\nAct ("FOIA"). Your request, which is made as the attorney for the custodian of\nth\n\nPage 7\n\n\n\nprovide access to computerized data, and records contammg \'"personal\nidentification numbers" used for computer security functions are specifically\nexempt from disclosure under the FOIA. 23\n\nSincerely,\n\n\n ✓\n               -----.\n           _ ... ------- ~-\n  .::;--..::.:_____ - - - - --- - -\n                                      L\n                                          /~~7\n                                          /~\n\nLESLIE RUTLEDG E\nAttorney General\n\n\n\n\n23 Ark. Code Ann. § 25- 19-1OS(b )( I I). See also Op. Att \'y Gen. 20 18-064.\n\f',
                {
                    "OpinionCluster": {
                        "judges": "LESLIE RUTLEDGE, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2023-121.pdf
            (
                "Opinion No. 2023-121\nJanuary 4, 2023\nSteven Nichols\nPost Office Box 7866\nLittle Rock, Arkansas 72217\nDear Mr. Nichols:\nI am writing in response to your request, made under A.C.A. § 7-9-107, that I certify the popular\nname and ballot title for a proposed constitutional amendment.\n\nMy decision to certify or reject a popular name and ballot title is unrelated to my view of the\nproposed measure’s merits. I am not authorized to consider the measure’s merits when considering\ncertification.\n1. Request.\n\nallot title, stating my reasons therefor, and to instruct you to “redesign” your proposed\nconstitutional amendment.\n\nDeputy Attorney General Ryan Owsley prepared this opinion, which I hereby approve.\nSincerely,\n\n\n\nTIM GRIFFIN\nAttorney General\n\f",
                {
                    "OpinionCluster": {
                        "judges": "TIM GRIFFIN, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2024-080.pdf
            (
                "Opinion No. 2024-080\n\nJune 6, 2025\n\nThe Honorable Jon S. Eubanks\nState Representative\nPost Office Box 34\nSubiaco, Arkansas 72865\n\nDear Representative Eubanks:\n\nYou have requested my opinion regarding whether the Westark Area Council of Boy Scouts of\nAmerica (“Boy Scouts”) 1 can lawfully sell part of its real property “to raise funds for various future\nprojects and endeavors.” You report that, pursuant to Act 167 of 1973, the Boy Scouts purchased—\nsubject to certain conditions—2,840 acres in Loga\n\nl its ownership interests\nin the property to the Boy Scouts in 1991, then that deed resolved the survey issue.\n\nAssistant Attorney General Jodie Keener prepared this opinion, which I hereby approve.\n\nSincerely,\n\n\nTIM GRIFFIN\nAttorney General\n\n\n\n\n26\n  26A C.J.S. Deeds § 217 (Dec. 2023 update) (stating that courts will look to “contemporaneous documents” that are\nincorporated by reference (emphasis added)); cf. Eddleman v. Estate of Farmer, 294 Ark. 8, 10, 740 S.W.2d 141, 142\n(1987) (“Wills may validly incorporate by reference a document or paper, not witnessed as a will, if it was in existence\nat the time of the execution of the will and is identified by clear proof.” (emphasis added) (citing Montgomery v.\nBlankenship, 217 Ark. 357, 361, 230 S.W.2d 51, 54 (1950)).\n27\n     Act 38 of 1991, §§ 1, 2.\n28\n     Act 38 of 1991, § 2.\n\f",
                {
                    "OpinionCluster": {
                        "judges": "TIM GRIFFIN, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2025-119.pdf
            (
                "                                          TIM GRIFFIN\n                                           ATTORNEY GENERAL\n\nOpinion No. 2025-119\n\nApril 22, 2026\n\nThe Honorable Ryan A. Rose\nState Representative\n819 Powderhorn Circle\nVan Buren, Arkansas 72956\n\nDear Representative Rose:\n\nI am writing in response to your request for my opinion on the Arkansas Ethics Commission’s\nRules on Gifts and items given to social workers at an event.\n\nYou note that—to show appreciation for social workers’ “critical wor\n\nnot exceed $100,\nunless it is reimbursed down to $100 or less within 10 days or returned within 30 days.19\n\nAssistant Attorney General William R. Olson prepared this opinion, which I hereby approve.\n\nSincerely,\n\n\n\nTIM GRIFFIN\nAttorney General\n\n\n\n\n18\n     See also 21 C.A.R. § 1-101(2)(B)(vii) (mirroring the statutory definition).\n19\n     A.C.A. § 21-8-402(5)(B)(iii), (vii)(b); 21 C.A.R. § 1-101(2)(B)(iii), (vii)(b).\n\f",
                {
                    "OpinionCluster": {
                        "judges": "TIM GRIFFIN, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2026-084.pdf
            (
                "                                       TIM GRIFFIN\n                                       ATTORNEY GENERAL\n\n\nOpinion No. 2026-084\n\nOctober 30, 2026\n\nThe Honorable Scott Flippo\nState Senator\nPost Office Box 705\nBull Shoals, Arkansas 72619\n\nDear Senator Flippo:\n\nYou recently submitted a request on behalf of a constituent, seeking this Office’s “review and\noversight regarding governance actions taken involving an Arkansas nonprofit corporation,\nHospice of the Ozarks, Inc. and its sole member organi\n\nope of an Attorney General opinion. Such\nmatters must instead be addressed by private counsel or by a court. 4\n\nAssistant Attorney General Jodie Keener prepared this opinion, which I hereby approve.\n\nSincerely,\n\n\nTIM GRIFFIN\nAttorney General\n\n\n\n\n2\n    See Ark. Att’y Gen. Ops. 2018-040, 2007-322, 2003-355, 2002-120.\n3\n  Ark. Att’y Gen. Ops. 2017-032, 2012-044, 2002-340. The Attorney General is statutorily prohibited from engaging\nin the private practice of law. A.C.A. § 25-16-701.\n4\n This matter was previously the subject of a lawsuit, Joe Dillard, et al. v. Baxter Cnty. Reg. Hosp., Inc., et al., Baxter\nCounty Circuit Court No. 03CV-25-638. That lawsuit has since been dismissed.\n\f",
                {
                    "OpinionCluster": {
                        "judges": "TIM GRIFFIN, Attorney General"
                    }
                },
            ),
            # https://opinionstorage.blob.core.windows.net/opinions/2026-118.pdf
            (
                "                                       TIM GRIFFIN\n                                       ATTORNEY GENERAL\n\n\nOpinion No. 2026-118\n\nNovember 2, 2026\n\nMr. Stephen Bright\nChief Taxpayer Services Officer\nArkansas Secretary of State’s Office\n500 Woodlane Avenue, Suite 256\nLittle Rock, Arkansas 72201\n\nDear Mr. Bright:\n\nYou have requested an opinion from this Office regarding the Arkansas Freedom of Information\nAct (FOIA). Your request, which is made as the subject of the records, is based on A.C.A.\n§ \n\n Op. 2026-065.\n\fStephen Bright\nOpinion No. 2026-118\nPage 7\n\n\nThis opinion was prepared by Deputy Attorney General Kelly Summerside, with the concurrence\nof Chief Deputy Attorney General Zach Mayo.36\n\nSincerely,\n     ~~£\nZACH MAYO\nChief Deputy Attorney General\n\n\n\n\n36\n Chief Deputy Zach Mayo was asked to oversee the preparation and issuance of this opinion because the Attorney\nGeneral recused from this opinion and delegated his authority to issue it.\n\f",
                {
                    "OpinionCluster": {
                        "judges": "ZACH MAYO, Chief Deputy Attorney General"
                    }
                },
            ),
        ],
        "juriscraper.opinions.united_states.attorney_general.laag": [
            # Verbatim Doctor excerpts of the signature block of real opinions,
            # at least one per year since 2011. Most are OCR text.
            # https://ag.louisiana.gov/Opinion/Download/11-0236
            (
                "We hope that this opinion has adequately addressed the legal issues you have raised.\nif our office can be of any further assistance, please do not hesitate to contact us.\n\nWith best regards,\n\nJAMES D. “BUDDY” CALDWELL\nATTORNEY GENERAL\n\nBY: < fn fi 2)\nEmalie A. Boyce” >\nAssistant Attorney Général\n\nJDC: EAB",
                {
                    "OpinionCluster": {
                        "judges": 'JAMES D. "BUDDY" CALDWELL, Attorney General'
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/11-0048
            # The name is split over two lines.
            (
                "opportunity to be of service. If you have any questions or comments, please contact our\nOffice.\n\nSincerely yours,\n\n“BUDDY” CALDWELL\n\nJAMES D.\n\nBY:\n\nCharles W. Belsom, Jr.\nAssistant Attorney General\n\nJDC:CWB.: irs",
                {},
            ),
            # https://ag.louisiana.gov/Opinion/Download/11-0243A
            (
                '       We trust this adequately responds to your request. However, if our office can be of\n       further assistance, please do not hesitate to contact us.\n\n                                                        Yours very trUly,\n\n                                                        JAMES D. "BUDDY" CALDWELL\n                                                        Attorney General\n\n                                                        By:   ~ ,4.. ~.JZ\'\n                                                              Benjamin A. Huxen II\n                                                              Assistant Attorney General\n       ..IDC/BAH II',
                {
                    "OpinionCluster": {
                        "judges": 'JAMES D. "BUDDY" CALDWELL, Attorney General'
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/12-0124
            # The signature covers the end of the name.
            (
                'We trust this adequately responds to your request. However. if our office can be\nof fu rther assistance. please do not hesitate to contact us.\n\n                                                 Yours very truly,\n\n                                                 JAMES D. "BU\n                                                 ATTORNEY EN\n\n\n                                         BY:\n\n\n\n..IDC/MJV/chb\n\n\n\n\n1 This office has previously opined that fair market value is best determined by public bid, after\nthe minimum bid is established by appraisal. The appraisal is a professional estimate that',
                {},
            ),
            # https://ag.louisiana.gov/Opinion/Download/13-0100
            (
                "We hope that this opinion has adequately addressed the legal issues you have raised.\n\\f our office can be of any further assistance, please do not hesitate to contact us.\nWith best regards,\n\nJAMES D. “BUDDY? CALDWELL\nATTORNEY GENERAL\n\nov( Lites Wthadl!\n\nAléssica MP Thornhill\nAssistant Attorney General\n\nJDC: JMPT",
                {
                    "OpinionCluster": {
                        "judges": 'JAMES D. "BUDDY" CALDWELL, Attorney General'
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/13-0135
            # A letter of the name is missing.
            (
                'questions about the response contained herein, please feel free to contact our\noffice.\n                                      Yours very truly,.\n\n                                          JAMES  "BUDDY" CALDWELL\n                                          ATTD NE GENERAL\n\n\n                                   BY:\n                                                       . ALLAN\n                                                      tt rney General\n\nJDC/MJV/chb',
                {},
            ),
            # https://ag.louisiana.gov/Opinion/Download/14-0178
            (
                "We hope that this opinion has adequately addressed the legal issues you have raised.\nIf our office can be of any further assistance, please do not hesitate to contact us.\n\nWith best regards,\n\nJAMES D. “BUDDY” CALDWELL\nATTORNEY GENERAL\n\nBY:\n\nAL 1\nMmalie A. Boyce\n\nAssistant BV eneral J)",
                {
                    "OpinionCluster": {
                        "judges": 'JAMES D. "BUDDY" CALDWELL, Attorney General'
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/15-0137
            (
                'We trust this adequately responds to your request. However, if our office can be of\nfurther assistance, please do not hesitate to contact us.\n\n\n                                          Yours very truly,\n\n                                          JAMES D. "BUDDY" CALDWELL\n                                          ATTORNEY GENERAL\n\n\n                                          By:    G2AA- i& I\'Y\\ r ~\n                                                 Richard L. McGilTlSeY\n                                                 Assistant Attorney General\nJDCI',
                {
                    "OpinionCluster": {
                        "judges": 'JAMES D. "BUDDY" CALDWELL, Attorney General'
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/15-0147
            (
                'We hope this sufficiently answers your inquiry; however, if we may be of any further\nassistance, please do not hesitate to contact our office.\n\n\n                                             With best regards,\n\n                                             JAMES D. "BUDDY" CALDWELL\n                                             A    NEY GENERAL\n\n\n                                      BY:\n                                             Pa icia H. Wilton\n                                             As istant Attorney General\n\nJDC:PHW',
                {
                    "OpinionCluster": {
                        "judges": 'JAMES D. "BUDDY" CALDWELL, Attorney General'
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/16-0047
            (
                "We hope that this opinion adequately addresses the legal issues you have raised. {f our\noffice can be of any further assistance, please do not hesitate to contact us.\n\nWith best regards,\n\nJEFF LANDRY\nATTORNEY GENERAL\n\nay. aden OC wlonerte,\n\nMadeline S. Carbonette\nAssistant Attorney General\n\nJL: MSC",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/16-0188
            # The name was not picked up.
            (
                "We hope this response sufficiently answers your inquiry. If we may be of further\nassistance, please do not hesitate to contact our office.\n\nSincerely yours,\n\nBy:\n\nZ i\nee er\nAssistant Attorney General\nJL/MSH/tp\n",
                {},
            ),
            # https://ag.louisiana.gov/Opinion/Download/17-0087A
            (
                "have been declined. Considering the foregoing, La. Atty. Gen. Op. No. 17-0087 is\nhereby recalled.\n\nVery truly yours,\n\nJEFF LANDRY\nATTORNEY GENERAL\n\nOHN C. MORRIS IV\nAssistant Attorney General\n\nJL:JCM\n",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/17-0034
            # The closing was not picked up.
            (
                "RNEY GENERAL\n\nBy:\n\nPATRICIA H. WILTON\nAssistant Attorney General\nJL:PHW\n\n* We reviewed the form you attached to your request that you advise is being used by another school",
                {},
            ),
            # https://ag.louisiana.gov/Opinion/Download/18-0062
            (
                "We hope that this opinion adequately addresses the legal issues you have raised. If our\noffice can be of any further assistance, please do not hesitate to contact us.\n\nWith best regards,\n\nJEFF LANDRY\nATTORNEY GENERA\n\nay. advo & Carlorette\n\nMadeline S. Carbonette\nAssistant Attorney General\n\nJL: MSC",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/19-0060
            (
                "We hope that this opinion has adequately addressed the legal issues you have raised.\ntf our office can be of any further assistance, please do not hesitate to contact us.\n\nWith best regards,\n\nJEFF LANDRY\nATTORNEY GENERAL\n\ntfrey M. Wale\nsistant Attorney General\n\nJL: JMW\n\n1 See also La. Atty. Gen. Op. No. 78-244, stating that, “[iJf, as discussed above, there are no rules or",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/20-0047
            (
                "We trust this adequately responds to your request. However, if our office can be of\nfurther assistance, please do not hesitate to contact us.\n\nWith best regards,\n\nJEFF LANDRY\nATTORNEY GENERAL\n\nC. Austin Holliday /\nAssistant Attorney General\n\nBY:\n\n® La. C.C. art. 10.",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/21-0032
            (
                "We hope that this opinion has adequately addressed the legal issues you have raised. If\nour office can be of any further assistance, please do not hesitate to contact us.\n\nYours very truly,\n\nJEFF LANDRY\nATTORNEY GENERAL\n\nstin H. Lester\nssistant Attorney General\n\n' See, La. Atty. Gen. Ops. No. 05-0210, 02-0240, 96-485 and 84-830.\n\n2 La. Atty. Gen. Op. No. 95-143.",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/22-0041
            (
                "We trust this adequately responds to your request. However, if our office can be of further\nassistance, please do not hesitate to contact us.\n\nBest regards,\n\nJEFF LANDRY\nATTORNEY GENERAL\n\nBY: _¢ 2 aoe ep ce\n\nGraig P. Cassag si\nAssistant Attorne\n\nJL/CPC",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/23-0049
            (
                "We hope this sufficiently answers your inquiry; however, if we may be of further\nassistance please do not hesitate to contact our office.\n\n                                            Sincerely,\n\n                                            JEFF LAN DRY\n                                            ATTO,NEY 9ENERAL\n\n                                      By:\n                                            Christoph r J. Ler) o\n                                                                     £-\n                                            Assistant Attornycf General",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/23-0040A
            (
                "our office can be of further assistance, please do not hesitate to contact us.\n\n\nWith best regards, I am,\n\n                                     Very truly yours,\n\n                                     JEFF LAN DRY\n\n\n                               By:\n\n\n\nJ L/RM S/cw\n\ncc:     Hon. Philip Padgett, M.D., Coroner, West Baton Rouge Parish\n        Hon. Mark Holder, M.D., Coroner, Sabine Parish\n\x0c",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/23-0111
            (
                "We trust that this opinion of the Attorney General adequately responds to your inquiry.\nHowever, if our office can be of further assistance, please do not hesitate to contact us.\n\n                                                        With best regards,\n\n                                                        JEFF LANDRY\n                                                        ATTORNEY GENERAL\n\n\n                                                BY:\n\n\n\n\n                                                        OLIVIA G. BOUDIAUX\n                                                        ASSISTANT ATTbRNEY GENERAL\n\n\nJL:OGB",
                {
                    "OpinionCluster": {
                        "judges": "JEFF LANDRY, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/24-0114
            (
                "violations. We trust this adequately responds to your request. However, if our office can\nbe of further assistance, please do not hesitate to contact us.\n\n\n                                                  With best regards,\n\n                                                  LIZ MURRILL\n                                                  ATTO NEY GNERAL\n\n                                           BY:                                \\\n                                                  TERRELT. kENT -_)\n                                                  ASSISTANT ATTORNEY GENERAL\nLM: TK",
                {
                    "OpinionCluster": {
                        "judges": "LIZ MURRILL, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/24-0066
            # The signature covers the end of the name.
            (
                "We hope that this opinion has adequately addressed the questions you have submitted.\nif our office can be of any further assistance, please do not hesitate to contact us.\n\nWith best regards,\n\nLIZ MUR\nATT, RAL\n\n?\n\nyay. Seep, Ph.D.\nAséistant Atieétney General\n\nBY",
                {},
            ),
            # https://ag.louisiana.gov/Opinion/Download/25-0122A
            (
                "We hope that this opinion adequately addresses the legal issues you have raised. If our\noffice can be of any further assistance, please do not hesitate to contact us.\n\nWith best regards,\n\nLIZ MURRILL\nATTORNEY GENERAL\n\nBY: Hann Pylias\nHarley Fredieu\nAssistant Attorney General\n\nLM: HF",
                {
                    "OpinionCluster": {
                        "judges": "LIZ MURRILL, Attorney General"
                    }
                },
            ),
            # https://ag.louisiana.gov/Opinion/Download/26-0057
            (
                "the District's proposed loan program may be permissible under La. Const. art. VII, § 14(A)\nif it satisfies an applicable exception within La. Const. art. VII, §14(B).\n\nYours very truly,\n\nLIZ MURRILL\nATTORNEY GENERAL\n\nBY: ZTE\n\n\"Jason O. Decker\nAssistant Attorney General\n\nLM/JOD",
                {
                    "OpinionCluster": {
                        "judges": "LIZ MURRILL, Attorney General"
                    }
                },
            ),
        ],
        "juriscraper.opinions.united_states.attorney_general.mdag": [
            (
                "\nGen. 225 ]                                                    225\n\n                          TAXATION\nPROPERTY TAX – APPLICABILITY OF HOMESTEAD TAX CREDIT\n    TO SPECIAL BENEFIT DISTRICT TAXES\n\n                       December 19, 2014\n",
                {
                    "OpinionCluster": {
                        "date_filed": "2014-12-19",
                        "date_filed_is_approximate": False,
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.pa": [
            (
                "\n                          [J-62-2024] [MO: McCaffery, J.]\n                   IN THE SUPREME COURT OF PENNSYLVANIA\n                               WESTERN DISTRICT\n\n\n IN THE INTEREST OF: S.W., A MINOR               :     No. 14 WAP 2024\n                                                 :\n                                                 :     Appeal from the Order of the\n APPEAL OF: S.W., MINOR, AND                     :     Superior Court entered March 13,\n ALLEGHENY COUNTY OFFICE OF                      :     2024, at No. 22 WDA 2023,\n CHILDREN, YOUTH AND FAMILIES                    :     Vacating and Remanding the\n                                                 :     Order of the Court of Common Pleas\n                                                 :     Allegheny County Juvenile Division\n                                                 :     entered November 8, 2022, at\n                                                 :     No. CP-02-DP-0000729-2020.\n                                                 :\n                                                 :     ARGUED: October 8, 2024\n\n\n                                CONCURRING OPINION\n\n\nJUSTICE BROBSON                                                DECIDED: APRIL 25, 2025\n       I agree with the Majority insofar as it concludes that the General Assembly’s\n",
                {
                    "Docket": {
                        "appeal_from_str": "Pennsylvania Superior Court",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.mich": [
            # https://www.courtlistener.com/api/rest/v4/opinions/10771292/
            (
                "Kimberly K. Muschong\n\n\n\n       C-SPINE ORTHOPEDICS, PLLC v PROGRESSIVE MICHIGAN INSURANCE COMPANY\n               WALLACE v SUBURBAN MOBILITY AUTHORITY FOR REGIONAL\n                                  TRANSPORTATION\n\n           Docket Nos. 165537, 165538, and 165964. Argued on application for leave to appeal on\n      November 13, 2024. Decided July 3, 2025.\n\n  ",
                {
                    "Docket": {
                        "docket_number": "165537, 165538, and 165964",
                        "case_name": "C-Spine Orthopedics, Pllc v Progressive Michigan Insurance Company; Wallace v Suburban Mobility Authority for Regional; Transportation",
                    },
                    "OpinionCluster": {
                        "case_name": "C-Spine Orthopedics, Pllc v Progressive Michigan Insurance Company; Wallace v Suburban Mobility Authority for Regional; Transportation"
                    },
                },
            ),
            #         https://www.courtlistener.com/opinion/10362821/d/
            (
                "Michigan Supreme Court\n               Lansing, Michigan\n\n\n\n\nSyllabus\n             Chief Justice:              Justices:\n                                                        Elizabeth T. Clement       Brian K. Zahra\n                                                                                   Richard H. Bernstein\n                                                                                   Megan K. Cavanagh\n                                                                                   Elizabeth M. Welch\n                                                                                   Kyra H. Bolden\n                                                                                   Kimberly A. Thomas\n\n             This syllabus constitutes no part of the opinion of the Court but has been\n             prepared by the Reporter of Decisions for the convenience of the reader.\n\n\n\n                         DINE BRANDS GLOBAL, INC v EUBANKS\n                        THE WALT DISNEY COMPANY v EUBANKS\n\n      Docket Nos. 165391 and 165392. Argued on application for leave to appeal October 10,",
                {
                    "Docket": {
                        "docket_number": "165391 and 165392",
                        "case_name": "Dine Brands Global, Inc v Eubanks; The Walt Disney Company v Eubanks",
                    },
                    "OpinionCluster": {
                        "case_name": "Dine Brands Global, Inc v Eubanks; The Walt Disney Company v Eubanks",
                    },
                },
            ),
        ],
        "juriscraper.opinions.united_states.state.colo": [
            (
                "<b></b><p><span> Thomas Ray Collins, Petitioner <br> v.</span><span> <br> The People of the State of Colorado.</span> Respondent </p>\n<p>No. 25SC546</p>\n<p><span>Supreme Court of Colorado, En Banc.</span></p>",
                {
                    "Docket": {
                        "docket_number": "25SC546",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.coloctapp": [
            (
                "25CA0167 Brauweiler v National Jewish 12-18-2025\nCOLORADO COURT OF APPEALS\n\nCourt of Appeals No. 25CA0167\nCity and County of Denver District Court No. 23CV31536\nHonorable Andrew J. Luxen, Judge",
                {
                    "Docket": {
                        "docket_number": "25CA0167",
                    }
                },
            )
        ],
        "juriscraper.opinions.united_states.state.fladistctapp_4": [
            (
                "DISTRICT COURT OF APPEAL OF THE STATE OF FLORIDA\nFOURTH DISTRICT\n\nK.H., the Mother,\nAppellant,\n\nv.\n\nDEPARTMENT OF CHILDREN AND FAMILIES and\nGUARDIAN AD LITEM,\nAppellees.\n\nNo. 4D2025-1910\n\n[December 3, 2025]",
                {
                    "OpinionCluster": {
                        "case_name": "K.H., the Mother v. Department of Children and Families and Guardian Ad Litem",
                        "case_name_short": "",
                    },
                    "Docket": {
                        "case_name": "K.H., the Mother v. Department of Children and Families and Guardian Ad Litem",
                        "case_name_short": "",
                    },
                },
            ),
            (
                "DISTRICT COURT OF APPEAL OF THE STATE OF FLORIDA\nFOURTH DISTRICT\n\nD.G., the mother,\nAppellant,\n\nv.\n\nDEPARTMENT OF CHILDREN AND FAMILIES and\nSTATEWIDE GUARDIAN AD LITEM OFFICE o/b/o J.G.,\nAppellees.\n\nNo. 4D2026-2073\n\n[November 18, 2026]",
                {
                    "OpinionCluster": {
                        "case_name": "D.G., the Mother v. Department of Children and Families and Statewide Guardian Ad Litem Office O/B/O J.G.",
                        "case_name_short": "",
                    },
                    "Docket": {
                        "case_name": "D.G., the Mother v. Department of Children and Families and Statewide Guardian Ad Litem Office O/B/O J.G.",
                        "case_name_short": "",
                    },
                },
            ),
            (
                "DISTRICT COURT OF APPEAL OF THE STATE OF FLORIDA\nFOURTH DISTRICT\n\nVINCE VANNI, EMERENTIANA CIANA MAGLIO and\nCORAGGIO KENNETH MAGLIO,\nAppellants,\n\nv.\n\nGUARDIANSHIP OF CLAUDETTE C. VANNI,\nan alleged incapacitated person, and\nCLAUDETTE RENEE VANNI BOWMAN,\nAppellees.\n\nCase Nos. 4D2025-1916 and 4D2025-2030\n\n[December 9, 2026]",
                {
                    "OpinionCluster": {
                        "case_name": "Vince Vanni, Emerentiana Ciana Maglio and Coraggio Kenneth Maglio v. Guardianship of Claudette C. Vanni, an Alleged Incapacitated Person, and Claudette Renee Vanni Bowman",
                        "case_name_short": "",
                    },
                    "Docket": {
                        "case_name": "Vince Vanni, Emerentiana Ciana Maglio and Coraggio Kenneth Maglio v. Guardianship of Claudette C. Vanni, an Alleged Incapacitated Person, and Claudette Renee Vanni Bowman",
                        "case_name_short": "",
                    },
                },
            ),
            (
                "DISTRICT COURT OF APPEAL OF THE STATE OF FLORIDA\nFOURTH DISTRICT\n\nIN THE INTEREST OF A.B., a child.\n\nNo. 4D2026-0123\n\n[January 10, 2026]",
                {
                    "OpinionCluster": {
                        "case_name": "In the Interest of A.B., a Child.",
                        "case_name_short": "",
                    },
                    "Docket": {
                        "case_name": "In the Interest of A.B., a Child.",
                        "case_name_short": "",
                    },
                },
            ),
        ],
    }

    def test_extract_from_text(self):
        """Test that extract_from_text returns the expected data."""
        # prevent logger.error calls to be triggered
        logging.disable(logging.CRITICAL)
        for module_string, test_cases in self.test_data.items():
            package, module = module_string.rsplit(".", 1)
            mod = __import__(
                f"{package}.{module}", globals(), locals(), [module]
            )
            site = mod.Site()

            # ensure that if no data is parsed, a dict is returned
            # also, this ensures that there are no uncontrolled exceptions
            self.assertTrue(
                isinstance(
                    site.extract_from_text("Lorem ipsum dolorem..."), dict
                )
            )
            for test_case in test_cases:
                self.assertEqual(
                    site.extract_from_text(test_case[0]), test_case[1]
                )
        logging.disable(logging.NOTSET)

    def test_extract_from_text_properly_implemented(self):
        """Ensure that extract_from_text is properly implemented."""

        module_strings = build_module_list(
            "juriscraper.opinions.united_states"
        )
        for module_string in module_strings:
            package, module = module_string.rsplit(".", 1)
            mod = __import__(
                f"{package}.{module}", globals(), locals(), [module]
            )
            if mod.Site.extract_from_text == OpinionSite.extract_from_text:
                # Method is not overridden, so skip it.
                continue
            self.assertIn(
                module_string,
                self.test_data.keys(),
                msg=f"{module_string} not yet added to extract_from_text test data.",
            )

    def test_valid_date_format(self):
        """Is the returned date format valid for a Django model date field?

        Django models will accept date objects and strings. If a string is not
        in the database datestring format, it will error

        ```
        django.core.exceptions.ValidationError:
        [“July 29, 2022" value has an invalid date format. It must be in YYYY-MM-DD format.]
        ```

        Even if the database accepts a disambiguation format, let's standardize
        to the ISO format YYYY-MM-DD or YYYY/MM/DD

        psql $ show datestyle
        > ISO, MDY
        """
        for module_string, test_cases in self.test_data.items():
            for test_case in test_cases:
                for dic in test_case[1].values():
                    if isinstance(dic, str):  # skip citation string
                        continue

                    for key, value in dic.items():
                        if "date" not in key or key in [
                            "date_blocked",
                            "date_filed_is_approximate",
                        ]:
                            continue

                        if isinstance(value, str):
                            try:
                                datetime.strptime(value, "%Y/%m/%d")
                            except ValueError:
                                try:
                                    datetime.strptime(value, "%Y-%m-%d")
                                except ValueError:
                                    self.fail(
                                        f"Date string not in valid ISO format {module_string} '{key}' '{value}'"
                                    )
                        elif not isinstance(value, date):
                            self.fail(
                                f"Not an accepted type for a date field {module_string} '{key}' '{value}'"
                            )
