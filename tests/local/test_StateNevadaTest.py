import json

from pydantic import ValidationError

from juriscraper.state.common.acis import ACISCourtsParser
from juriscraper.state.nevada.cases import (
    NevadaCase,
    NevadaCaseInfoParser,
    NevadaCaseListParser,
    NevadaOriginatingCase,
)
from juriscraper.state.nevada.courts import NevadaCourtID
from juriscraper.state.nevada.docket_entries import (
    NevadaDocketEntryListParser,
)
from juriscraper.state.nevada.documents import NevadaDocumentAccessParser
from juriscraper.state.nevada.parties import NevadaPartyListParser
from tests import TESTS_ROOT_EXAMPLES_STATES
from tests.local.PacerParseTestCase import PacerParseTestCase

NEVADA_ROOT = TESTS_ROOT_EXAMPLES_STATES / "nevada"


class NevadaParseTest(PacerParseTestCase):
    """Test parsing of Nevada court API data"""

    def setUp(self):
        self.maxDiff = 200000

    def test_parties(self):
        path_root = NEVADA_ROOT / "parties"
        self.parse_files(path_root, "*.compare.json", NevadaPartyListParser)

    def test_courts(self):
        path_root = NEVADA_ROOT / "courts"
        self.parse_files(path_root, "*.compare.json", ACISCourtsParser)

    def test_cases(self):
        path_root = NEVADA_ROOT / "cases"
        self.parse_files(path_root, "*.compare.json", NevadaCaseListParser)

    def test_case_info(self):
        path_root = NEVADA_ROOT / "case_info"
        self.parse_files(path_root, "*.compare.json", NevadaCaseInfoParser)

    def test_docket_entries(self):
        path_root = NEVADA_ROOT / "docket_entries"
        self.parse_files(
            path_root, "*.compare.json", NevadaDocketEntryListParser
        )

    def test_documents(self):
        path_root = NEVADA_ROOT / "documents"
        self.parse_files(
            path_root, "*.compare.json", NevadaDocumentAccessParser
        )

    def test_originating_court_ids(self):
        """Are originating court names mapped to the right court?"""
        for name, expected in (
            ("Las Vegas Municipal Court", NevadaCourtID.MUNICIPAL),
            ("Las Vegas Justice Court", NevadaCourtID.JUSTICE_COURT),
            ("Clark County Justice Court", NevadaCourtID.JUSTICE_COURT),
            ("Reno Justice Court, Washoe County", NevadaCourtID.JUSTICE_COURT),
            ("Supreme Court", NevadaCourtID.SUPREME_COURT),
            ("Clark Co.", NevadaCourtID.DISTRICT_8),
            ("Carson City", NevadaCourtID.DISTRICT_1),
            ("Nye Co.", NevadaCourtID.DISTRICT_5),
            ("Humboldt Co.", NevadaCourtID.DISTRICT_6),
            (
                "Second Judicial District Court, Washoe County",
                NevadaCourtID.DISTRICT_2,
            ),
        ):
            with self.subTest(name=name):
                case = NevadaOriginatingCase.model_validate(
                    {"originatingCourtName": name}
                )
                self.assertEqual(case.court_id, expected)

    def test_docket_number_validation(self):
        """Do cases accept known docket number formats and reject others?"""
        path = NEVADA_ROOT / "case_info" / "92795-COA.compare.json"
        raw = json.loads(path.read_text())
        for number in ("92795", "92795-COA", "ADKT 0623"):
            with self.subTest(number=number):
                raw["caseHeader"]["caseNumber"] = number
                case = NevadaCase.model_validate(raw)
                self.assertEqual(case.docket_number, number)
        for number in ("", "92795-XYZ", "ADKT", "SC2025-0001"):
            with self.subTest(number=number):
                raw["caseHeader"]["caseNumber"] = number
                with self.assertRaises(ValidationError) as cm:
                    NevadaCase.model_validate(raw)
                self.assertEqual(
                    [e["type"] for e in cm.exception.errors()],
                    ["nevada_docket_number_validator"],
                )

    def test_deserialization_idempotency(self):
        path_root = NEVADA_ROOT / "serialized"
        files = list(path_root.glob("*.json"))
        self.assertTrue(files, f"No serialized examples in {path_root}")
        for file in files:
            with self.subTest(file=file):
                text = file.read_text()
                serialized = json.loads(text)
                deserialized = NevadaCase.deserialize(text)
                output = json.loads(deserialized.model_dump_json())
                self.assertEqual(serialized, output)
