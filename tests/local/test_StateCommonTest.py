import re
import unittest
from datetime import date

from pydantic import BaseModel, ValidationError

from juriscraper.state.common.params import (
    ANCHOR_DATE,
    InferrableDateRange,
    anchor_date,
)
from juriscraper.state.common_models import CleanString, HarmonizedCaseName


class InferrableDateRangeTest(unittest.TestCase):
    def assert_range(self, shorthand, anchor, start, end):
        with self.subTest(shorthand=shorthand, anchor=anchor):
            with anchor_date(anchor):
                result = InferrableDateRange.model_validate(shorthand)
            self.assertEqual((result.start, result.end), (start, end))

    def test_offsets(self):
        anchor = date(2026, 7, 1)
        for shorthand, start, end in [
            ("-4d", date(2026, 6, 27), anchor),
            ("+2w", anchor, date(2026, 7, 15)),
            ("-3d,+1d", date(2026, 6, 28), date(2026, 7, 2)),
            (" -3d , +1d ", date(2026, 6, 28), date(2026, 7, 2)),
            # Offsets written latest-first are put in order
            ("-1d,-4d", date(2026, 6, 27), date(2026, 6, 30)),
        ]:
            self.assert_range(shorthand, anchor, start, end)

    def test_month_end_and_leap_years(self):
        for shorthand, anchor, start in [
            ("-1m", date(2026, 3, 31), date(2026, 2, 28)),
            ("-1m", date(2024, 3, 31), date(2024, 2, 29)),
            ("-1y", date(2024, 2, 29), date(2023, 2, 28)),
            ("-4y", date(2024, 2, 29), date(2020, 2, 29)),
        ]:
            self.assert_range(shorthand, anchor, start, anchor)

    def test_object_input(self):
        result = InferrableDateRange.model_validate(
            {"start": "2026-01-01", "end": "2026-01-31"}
        )
        self.assertEqual(result.start, date(2026, 1, 1))
        self.assertEqual(result.end, date(2026, 1, 31))

    def test_invalid_shorthand(self):
        for shorthand in ["", "4d", "-4", "-4h", "-1d,", "-1d,-2d,-3d"]:
            with (
                self.subTest(shorthand=shorthand),
                self.assertRaises(ValidationError),
            ):
                InferrableDateRange.model_validate(shorthand)

    def test_out_of_range_offsets(self):
        """Overflows in the date arithmetic surface as ValidationErrors"""
        for shorthand in [
            "-999999999d",
            "-9999999999d",
            "-142857143w",
            "+99999999999m",
            "+8000y",
            "+2147483648y",
        ]:
            with (
                self.subTest(shorthand=shorthand),
                self.assertRaises(ValidationError),
            ):
                InferrableDateRange.model_validate(shorthand)

    def test_anchor_date_restored(self):
        outer, inner = date(2026, 7, 1), date(2020, 1, 1)
        self.assertIsNone(ANCHOR_DATE.get())
        with anchor_date(outer):
            with self.assertRaises(RuntimeError), anchor_date(inner):
                self.assertEqual(ANCHOR_DATE.get(), inner)
                raise RuntimeError
            self.assertEqual(ANCHOR_DATE.get(), outer)
        self.assertIsNone(ANCHOR_DATE.get())

    def test_json_schema(self):
        """The schema describes the object and the shorthand string"""
        object_schema, string_schema = InferrableDateRange.model_json_schema()[
            "anyOf"
        ]
        self.assertEqual(set(object_schema["properties"]), {"start", "end"})
        self.assertEqual(string_schema["type"], "string")
        for shorthand in ["-4d", "-3d,+1d", "-1d,-4d", " -3d , +1d "]:
            with self.subTest(shorthand=shorthand):
                self.assertRegex(shorthand, string_schema["pattern"])
        for shorthand in ["4d", "-4h", "-1d,-2d,-3d", "x-4d"]:
            with self.subTest(shorthand=shorthand):
                self.assertIsNone(
                    re.search(string_schema["pattern"], shorthand)
                )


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
