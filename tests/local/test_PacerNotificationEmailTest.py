from juriscraper.pacer.email import (
    NotificationEmail,
    NotificationEmailData,
    S3NotificationEmail,
)
from tests import TESTS_ROOT_EXAMPLES_PACER
from tests.local.PacerParseTestCase import PacerParseTestCase

TESTS_ROOT_EXAMPLES_PACER_NEF = TESTS_ROOT_EXAMPLES_PACER / "nef"
TESTS_ROOT_EXAMPLES_PACER_NEF_S3 = TESTS_ROOT_EXAMPLES_PACER / "nef" / "s3"
TESTS_ROOT_EXAMPLES_PACER_NDA_S3 = TESTS_ROOT_EXAMPLES_PACER / "nda"


class PacerNotificationEmailTest(PacerParseTestCase):
    def setUp(self):
        self.maxDiff = 200000

    def test_notification_emails(self):
        self.parse_files(
            TESTS_ROOT_EXAMPLES_PACER_NEF,
            "*.html",
            NotificationEmail,
            NotificationEmailData,
        )


class S3PacerNotificationEmailTest(PacerParseTestCase):
    def setUp(self):
        self.maxDiff = 200000

    def test_notification_emails_s3(self):
        self.parse_files(
            TESTS_ROOT_EXAMPLES_PACER_NEF_S3,
            "*.txt",
            S3NotificationEmail,
            NotificationEmailData,
        )


class S3PacerNdaNotificationEmailTest(PacerParseTestCase):
    def setUp(self):
        self.maxDiff = 200000

    def test_notification_emails_s3(self):
        self.parse_files(
            TESTS_ROOT_EXAMPLES_PACER_NDA_S3,
            "*.txt",
            S3NotificationEmail,
            NotificationEmailData,
        )
