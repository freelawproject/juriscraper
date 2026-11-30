#!/usr/bin/env python


from juriscraper.pacer import AttachmentPage
from juriscraper.pacer.attachment_page import AttachmentPageData
from tests import TESTS_ROOT_EXAMPLES_PACER
from tests.local.PacerParseTestCase import PacerParseTestCase


class PacerParseAttachmentPageTest(PacerParseTestCase):
    def setUp(self):
        self.maxDiff = 200000

    def test_parsing_attachment_pages(self):
        path_root = TESTS_ROOT_EXAMPLES_PACER / "attachment_pages"
        self.parse_files(
            path_root, "*.html", AttachmentPage, AttachmentPageData
        )
