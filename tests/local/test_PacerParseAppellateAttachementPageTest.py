#!/usr/bin/env python


from juriscraper.pacer import AppellateAttachmentPage
from juriscraper.pacer.appellate_attachment_page import (
    AppellateAttachmentPageData,
)
from tests import TESTS_ROOT_EXAMPLES_PACER
from tests.local.PacerParseTestCase import PacerParseTestCase


class PacerParseAppellateAttachmentPageTest(PacerParseTestCase):
    def setUp(self):
        self.maxDiff = 200000

    def test_parsing_appellate_attachment_pages(self):
        path_root = TESTS_ROOT_EXAMPLES_PACER / "appellate_attachment_pages"

        self.parse_files(
            path_root,
            "ca*.html",
            AppellateAttachmentPage,
            AppellateAttachmentPageData,
        )
