#!/usr/bin/env python


from juriscraper.pacer import DownloadConfirmationPage
from juriscraper.pacer.download_confirmation_page import (
    DownloadConfirmationPageData,
)
from tests import TESTS_ROOT_EXAMPLES_PACER
from tests.local.PacerParseTestCase import PacerParseTestCase


class PacerParseDownloadConfirmationPage(PacerParseTestCase):
    def setUp(self):
        self.maxDiff = 200000

    def test_parsing_attachment_pages(self):
        path_root = TESTS_ROOT_EXAMPLES_PACER / "confirmation_pages"
        self.parse_files(
            path_root,
            "*.html",
            DownloadConfirmationPage,
            DownloadConfirmationPageData,
        )
