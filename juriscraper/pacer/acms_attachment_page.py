import json
import pathlib
import pprint
import sys
import unicodedata
from datetime import date
from typing import Never, TypedDict

from typing_extensions import override

from juriscraper.lib.html_utils import strip_bad_html_tags_insecure
from juriscraper.lib.log_tools import make_default_logger
from juriscraper.lib.network_utils import AcmsApiClient
from juriscraper.lib.string_utils import convert_date_string

from .reports import BaseReport

logger = make_default_logger()


class ACMSAttachmentPageDataAttachment(TypedDict):
    attachment_number: int
    description: str
    page_count: int | None
    pacer_doc_id: str | None
    acms_document_guid: str | None
    cost: float | None
    date_filed: date | None
    permission: str | None
    file_size: int | None


class ACMSAttachmentPageData(TypedDict):
    pacer_doc_id: str | None
    pacer_case_id: str | None
    entry_number: int | None
    description: str | None
    date_filed: date | None
    date_end: date | None
    attachments: list[ACMSAttachmentPageDataAttachment]


class ACMSAttachmentPage(BaseReport):
    """Parse ACMS attachment pages' JSON."""

    def __init__(self, court_id: str, pacer_session=None) -> None:
        super().__init__(court_id, pacer_session)
        self._acms_json: dict | None = None
        self.api_client: AcmsApiClient | None = None
        if pacer_session is not None:
            self.api_client = AcmsApiClient(pacer_session, court_id)

    @override
    def _parse_text(self, text: str) -> None:
        """Store the ACMS JSON

        This does not, in fact, actually *parse* the data, it
        stores it for subsequent parsing, which happens in
        data().

        :param text: A unicode object
        :return: None
        """
        self._acms_json = {}
        try:
            attachment_json = json.loads(text)
            self.check_validity(attachment_json)
            if self.is_valid:
                self._acms_json = attachment_json
        except json.JSONDecodeError:
            self.is_valid = False

    def _clean_attachment_description(self, text: str) -> str:
        """
        This function extracts the description from a string with a specific
        format.

        Based on our analysis of ACMS examples, a valid attachment entry
        description string has the following structure:
            - Docket number, entry number, and attachment number (separated
              by hyphens)
            - A description of the entry
            - The description followed by a period (".") and the file format
              (e.g., ".pdf", ".txt")

        Args:
            text: The string containing the information.

        Returns:
            The extracted description as a string.
        """
        # Split the string on delimiters
        parts = text.split(" - ")

        # Validates if the string follows the expected format for ACMS
        # attachment entries.
        if len(parts) != 3:
            return text

        # Extract description before format extension
        return parts[-1].split(".")[0]

    def _parse_attachment_number(self, value: str) -> int:
        """
        Parse an ACMS attachment number into its integer form.

        Based on observed ACMS data, attachment numbers are represented as
        either:
            - A single integer (e.g., "2")
            - A dotted notation where the attachment number appears after the
          dot (e.g., "3.1", "3.2")

        This helper encapsulates the normalization logic so we can work
        with a consistent integer representation regardless of the input
        format.

        Examples:
            '2'   -> 2
            '3.1' -> 1
            '3.2' -> 2
        """
        if "." in value:
            _, attachment = value.split(".", 1)
            return int(attachment)
        return int(value)

    def check_validity(self, parsed_json: dict) -> None:
        """Place sanity checks here to make sure that the returned json is
        valid and not an error page or some other kind of problem.

        Set self.is_valid flag to True or False
        """
        if not all(
            x in parsed_json
            for x in ["caseDetails", "docketEntry", "docketEntryDocuments"]
        ):
            self.is_valid = False
            return
        self.is_valid = True

    async def query(self, case_id: str, entry_id: str) -> None:
        """
        Retrieves details for a specific docket entry and its attachments.

        This method first fetches all docket entries for a case, then isolates
        the target entry by its ID, and finally retrieves any associated
        attachments.

        :param case_id: The unique identifier of the case.
        :param entry_id: The unique identifier of the specific docket entry to
                         retrieve.
        """
        if self.api_client is None:
            raise AssertionError("session attribute cannot be None.")

        # Ensure ACMS user data is available before fetching attachments.
        # Attachment requests include user-specific data in the request body,
        # so the session must have the necessary authentication data
        # initialized beforehand.
        if not self.api_client.session.acms_user_data:
            await self.api_client.session.get_acms_auth_object(self.court_id)

        # Fetch Docket Entry Details
        docket_info = await self.api_client.get_docket_entries(case_id)

        # Find the specific docket entry by its ID.
        # If the entry is not found, 'entry_data' will be None.
        entry_data = next(
            filter(
                lambda v: v["docketEntryId"] == entry_id,
                docket_info["docketEntries"],
            ),
            None,
        )
        if not entry_data:
            logger.warning(
                "Docket entry with ID '%s' not found in case '%s'.",
                entry_id,
                case_id,
            )
            self.is_valid = False
            self._acms_json = {}
            return

        is_case_participant = docket_info["isUserCaseParticipant"]
        is_restricted_party_filing_entry = entry_data[
            "restrictedPartyFilingDocketEntry"
        ]

        attachment_list = await self.api_client.get_attachments(
            entry_id, is_case_participant, is_restricted_party_filing_entry
        )

        # Store the processed data and mark as valid.
        self.is_valid = True
        self._acms_json = {
            "caseDetails": {"caseId": case_id},
            "docketEntry": entry_data,
            "docketEntryDocuments": attachment_list,
        }

    @property
    def data(self) -> ACMSAttachmentPageData | dict[Never, Never]:
        """Extract relevant information from the JSON payload
        provided by the extension.

        :return: a dict containing the following fields:
            - pacer_doc_id: The id of the main document.
            - pacer_case_id: The pacer case id for this case.
            - entry_number - The value of the row we came from.

            - attachments: A list of attached items with the following fields:
                - attachment_number: The attachment number.
                - description: A description of the item.
                - page_count: The number of pages for the attachment.
                - pacer_doc_id: The pacer doc id for the attachment (a str).
                - acms_document_guid: The GUID of the document in ACMS.
        """
        if not self.is_valid:
            return {}
        if self._acms_json is None:
            raise AssertionError("_acms_json is absent.")

        case_details = self._acms_json["caseDetails"]
        docket_entry = self._acms_json["docketEntry"]
        de_text = strip_bad_html_tags_insecure(docket_entry["docketEntryText"])
        result: ACMSAttachmentPageData = {
            "pacer_doc_id": docket_entry["docketEntryId"],
            "pacer_case_id": case_details["caseId"],
            "entry_number": docket_entry["entryNumber"],
            "description": unicodedata.normalize(
                "NFKD", de_text.text_content()
            ),
            "date_filed": convert_date_string(docket_entry["createdOn"]),
            "date_end": convert_date_string(docket_entry["endDate"]),
            "attachments": [],
        }

        for row in self._acms_json["docketEntryDocuments"]:
            result["attachments"].append(
                {
                    "attachment_number": self._parse_attachment_number(
                        row["documentNumber"]
                    ),
                    "description": self._clean_attachment_description(
                        row["name"]
                    ),
                    "page_count": row["billablePages"],
                    "pacer_doc_id": docket_entry["docketEntryId"],
                    "acms_document_guid": row["docketDocumentDetailsId"],
                    "cost": row["cost"],
                    "date_filed": convert_date_string(row["createdOn"]),
                    "permission": row["documentPermission"],
                    "file_size": row["fileSize"],
                }
            )

        return result


def main():
    if len(sys.argv) != 2:
        print(
            "Usage: python -m juriscraper.pacer.acms_attachment_page filepath"
        )
        print("Please provide a path to a file to parse.")
        sys.exit(1)
    # Court ID is only needed for querying.
    report = ACMSAttachmentPage("cand")
    filepath = sys.argv[1]
    print(f"Parsing JSON file at {filepath}")
    with pathlib.Path(filepath).open() as f:
        text = f.read()
    report._parse_text(text)
    pprint.pprint(report.data, indent=2)


if __name__ == "__main__":
    main()
