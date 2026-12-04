import pathlib
import sys
import time
import unittest
from pathlib import Path
from typing import Protocol

import jsondate3 as json
import pydantic_core
from pydantic import BaseModel, TypeAdapter

from juriscraper.lib.test_utils import warn_or_crash_slow_parser


class _InformalParserProtocol(Protocol):
    """`PacerParseTestCase` is used for a number of thing besides `BaseReport` this informal protocol specifies the requirements of the value."""

    def __init__(self, court_id: str) -> None: ...
    @property
    def data(self) -> object: ...
    def _parse_text(self, text: str) -> None: ...


class PacerParseTestCase(unittest.TestCase):
    """A mixin to add a parsing test."""

    def parse_files(
        self,
        path_root: Path,
        file_ext: str,
        test_class: type[_InformalParserProtocol],
        data_type_expectation: type | None = None,
    ) -> None:
        """Can we do a simple query and parse?"""
        paths = sorted(pathlib.Path(path_root).rglob(file_ext))
        path_max_len = max(len(str(path)) for path in paths) + 2
        for i, path in enumerate(paths):
            t1 = time.time()
            sys.stdout.write(f"{i}. Doing {str(path).ljust(path_max_len)}")
            filename = path.name
            filename_sans_ext = filename.split(".")[0]
            json_path = path.parent / f"{filename_sans_ext}.json"

            court = filename_sans_ext.split("_")[0]
            report = test_class(court)

            # Try to read the file using utf-8.
            # If it fails fallback on iso-8859-1
            try:
                with path.open("rb") as f:
                    report._parse_text(f.read().decode("utf-8"))
            except UnicodeDecodeError:
                with path.open("rb") as f:
                    report._parse_text(f.read().decode("iso-8859-1"))

            # Does the metadata function work too? It usually, but not always,
            # gets called by report.data
            if hasattr(report, "metadata"):
                # Some reports don't have this method.
                _ = report.metadata

            data = report.data
            if isinstance(data, BaseModel) or (
                isinstance(data, list)
                and data
                and isinstance(data[0], BaseModel)
            ):
                data = pydantic_core.to_jsonable_python(data)

            # If a type is specified for `data`, validate the generated content.
            # Pydantic does not appreciate `dict[Never, Never]` so we filter those out
            # with `data != {}`. Pydantic also doesn't like validating against 3.11's
            # `TypedDict`, so we skip on that version.
            if (
                data_type_expectation is not None
                and data != {}
                and sys.version_info >= (3, 12)
            ):
                type_adapter = TypeAdapter(data_type_expectation)
                _ = type_adapter.validate_python(
                    data, strict=True, extra="forbid"
                )

            if not json_path.exists():
                with json_path.open("w") as f:
                    print(f"Creating new file at {json_path}")
                    json.dump(data, f, indent=2, sort_keys=True)
                continue
            data = json.loads(json.dumps(data, sort_keys=True))
            with json_path.open() as f:
                j = json.load(f)
                with self.subTest(
                    "Parsing PACER", file=filename, klass=test_class
                ):
                    self.assertEqual(j, data)
            t2 = time.time()
            duration = t2 - t1
            warn_or_crash_slow_parser(duration, max_duration=2)

            sys.stdout.write("✓\n")
