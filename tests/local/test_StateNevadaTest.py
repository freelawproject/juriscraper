import json

from juriscraper.state.common.acis import ACISCourtsParser
from juriscraper.state.nevada.arguments import NevadaCaseArgumentsParser
from juriscraper.state.nevada.cases import (
    NevadaCase,
    NevadaCaseInfoParser,
    NevadaCaseListParser,
)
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

    def test_hearings(self):
        path_root = NEVADA_ROOT / "hearings"
        self.parse_files(
            path_root, "*.compare.json", NevadaCaseArgumentsParser
        )

    def test_deserialization_idempotency(self):
        path_root = NEVADA_ROOT / "serialized"
        for file in path_root.glob("*.json"):
            with self.subTest(file=file):
                text = file.read_text()
                serialized = json.loads(text)
                deserialized = NevadaCase.deserialize(text)
                output = json.loads(deserialized.model_dump_json())
                self.assertEqual(serialized, output)
