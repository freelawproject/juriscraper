import json

from pydantic import ValidationError

from juriscraper.state.common.acis import ACISCourtsParser
from juriscraper.state.docket import (
    DocketTransfer,
    TransferDirection,
    TransferReason,
)
from juriscraper.state.florida.arguments import FloridaCaseArgumentsParser
from juriscraper.state.florida.cases import (
    FloridaCase,
    FloridaCaseInfoParser,
    FloridaCaseListParser,
)
from juriscraper.state.florida.docket_entries import (
    FloridaDocketEntryListParser,
)
from juriscraper.state.florida.documents import FloridaDocumentAccessParser
from juriscraper.state.florida.parties import FloridaPartyListParser
from tests import TESTS_ROOT_EXAMPLES_STATES
from tests.local.PacerParseTestCase import PacerParseTestCase

FLORIDA_ROOT = TESTS_ROOT_EXAMPLES_STATES / "florida"


class FloridaParseTest(PacerParseTestCase):
    """Test parsing of Florida court API data"""

    def setUp(self):
        self.maxDiff = 200000

    def test_parties(self):
        path_root = FLORIDA_ROOT / "parties"
        self.parse_files(path_root, "*.compare.json", FloridaPartyListParser)

    def test_courts(self):
        path_root = FLORIDA_ROOT / "courts"
        self.parse_files(path_root, "*.compare.json", ACISCourtsParser)

    def test_cases(self):
        path_root = FLORIDA_ROOT / "cases"
        self.parse_files(path_root, "*.compare.json", FloridaCaseListParser)

    def test_case_info(self):
        path_root = FLORIDA_ROOT / "case_info"
        self.parse_files(path_root, "*.compare.json", FloridaCaseInfoParser)

    def test_docket_entries(self):
        path_root = FLORIDA_ROOT / "docket_entries"
        self.parse_files(
            path_root, "*.compare.json", FloridaDocketEntryListParser
        )

    def test_documents(self):
        path_root = FLORIDA_ROOT / "documents"
        self.parse_files(
            path_root, "*.compare.json", FloridaDocumentAccessParser
        )

    def test_hearings(self):
        path_root = FLORIDA_ROOT / "hearings"
        self.parse_files(
            path_root, "*.compare.json", FloridaCaseArgumentsParser
        )

    def test_docket_number_validation(self):
        """Do cases reject unrecognized docket numbers?"""
        path = FLORIDA_ROOT / "case_info" / "4D2026-0606.compare.json"
        raw = json.loads(path.read_text())
        for number in ("", "2026-0606"):
            with self.subTest(number=number):
                raw["caseHeader"]["caseNumber"] = number
                with self.assertRaises(ValidationError) as cm:
                    FloridaCase.model_validate(raw)
                self.assertEqual(
                    [e["type"] for e in cm.exception.errors()],
                    ["florida_docket_number_validator"],
                )

    def test_explicit_transfers_preserved(self):
        """Are transfers supplied by the caller kept rather than derived?"""
        transfer = DocketTransfer(
            direction=TransferDirection.INBOUND,
            reason=TransferReason.WORKLOAD,
            court_id="flacirct",
            docket_number="2024-CA-001234",
        )
        constructed = FloridaCase.model_construct(
            originating_cases=[], transfers=[transfer]
        )
        self.assertEqual(constructed.transfers, [transfer])

        path = FLORIDA_ROOT / "serialized" / "2D1982-0416.json"
        serialized = json.loads(path.read_text())
        for transfers in ([], [transfer.model_dump(mode="json")]):
            with self.subTest(transfers=transfers):
                serialized["transfers"] = transfers
                case = FloridaCase.deserialize(json.dumps(serialized))
                self.assertEqual(
                    case.model_dump(mode="json")["transfers"], transfers
                )

    def test_deserialization_idempotency(self):
        path_root = FLORIDA_ROOT / "serialized"
        for file in path_root.glob("*.json"):
            with self.subTest(file=file):
                text = file.read_text()
                serialized = json.loads(text)
                deserialized = FloridaCase.deserialize(text)
                output = json.loads(deserialized.model_dump_json())
                self.assertEqual(serialized, output)
