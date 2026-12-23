import unittest

from pydantic import BaseModel, ValidationError

from juriscraper.state.common_models import CleanString, HarmonizedCaseName


class StringTypesTest(unittest.TestCase):
    class Model(BaseModel):
        text: CleanString = ""
        case_name: HarmonizedCaseName = ""
        optional_text: CleanString | None = ""
        optional_case_name: HarmonizedCaseName | None = ""

    def test_strings_are_cleaned(self):
        result = self.Model(
            text="<![CDATA[Filed]]>", case_name="Smith vs. Jones, et al."
        )
        self.assertEqual(result.text, "Filed")
        self.assertEqual(result.case_name, "Smith v. Jones")

    def test_non_strings_are_rejected(self):
        for field in ["text", "case_name"]:
            for value in [None, 5]:
                with (
                    self.subTest(field=field, value=value),
                    self.assertRaises(ValidationError),
                ):
                    self.Model.model_validate({field: value})

    def test_optional_none(self):
        result = self.Model(optional_text=None, optional_case_name=None)
        self.assertIsNone(result.optional_text)
        self.assertIsNone(result.optional_case_name)
