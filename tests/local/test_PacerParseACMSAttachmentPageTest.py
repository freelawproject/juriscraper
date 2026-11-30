from juriscraper.pacer import ACMSAttachmentPage
from juriscraper.pacer.acms_attachment_page import ACMSAttachmentPageData
from tests import TESTS_ROOT_EXAMPLES_PACER
from tests.local.PacerParseTestCase import PacerParseTestCase


class PacerParseAppellateDocketTest(PacerParseTestCase):
    """Can we parse the appellate dockets effectively?"""

    def setUp(self):
        self.maxDiff = 200000

    def test_parsing_appellate_dockets(self):
        path_root = (
            TESTS_ROOT_EXAMPLES_PACER / "appellate_attachment_pages" / "acms"
        )
        self.parse_files(
            path_root,
            "*.compare.json",
            ACMSAttachmentPage,
            ACMSAttachmentPageData,
        )
