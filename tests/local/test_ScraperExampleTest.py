#!/usr/bin/env python


import json
import logging
import pathlib
import sys
import time
import unittest
from types import GenericAlias

from pydantic import TypeAdapter

from juriscraper.lib.importer import build_module_list
from juriscraper.lib.string_utils import CaseNameTweaker
from juriscraper.lib.test_utils import (
    warn_generated_compare_file,
    warn_or_crash_slow_parser,
)
from juriscraper.OralArgumentSite import OralArgumentSiteItem


class ScraperExampleTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.maxDiff = 1000
        # Disable logging
        logging.disable(logging.CRITICAL)

    def tearDown(self):
        # Re-enable logging
        logging.disable(logging.NOTSET)

    async def run_tests_on_module_str(
        self, module_str: str, item_type_expectation: type | None = None
    ) -> None:
        """Finds all the $module_example* files and tests them with the sample
        scraper.
        """
        module_strings = build_module_list(module_str)
        num_scrapers = len(
            [s for s in module_strings if "backscraper" not in s]
        )
        max_len_mod_string = (
            max(len(mod) for mod in module_strings if "backscraper" not in mod)
            + 2
        )
        num_example_files = 0
        num_warnings = 0
        cnt = CaseNameTweaker()
        json_compare_extension = ".compare.json"
        json_compare_files_generated = []
        for module_string in module_strings:
            package, module = module_string.rsplit(".", 1)
            mod = __import__(
                f"{package}.{module}", globals(), locals(), [module]
            )
            if "backscraper" in module_string:
                continue

            sys.stdout.write(f"  {module_string.ljust(max_len_mod_string)} ")
            sys.stdout.flush()
            # module_parts:
            # [0]  - "juriscraper"
            # [1]  - "opinions" or "oral_args"
            # ...  - rest of the path
            # [-1] - module name
            module_parts = module_string.split(".")
            example_dir = pathlib.Path(
                "tests", "examples", module_parts[1], "united_states"
            )
            example_path = example_dir / module_parts[-1]
            paths = [
                path
                for path in example_dir.glob(f"{module_parts[-1]}_example*")
                if not path.name.endswith(json_compare_extension)
            ]
            self.assertTrue(
                paths,
                "No example file found for: %s! \n\nThe test looked in: "
                "%s"
                % (
                    module_string.rsplit(".", 1)[1],
                    pathlib.Path.cwd() / example_path,
                ),
            )
            num_example_files += len(paths)
            t1 = time.time()
            num_tests = len(paths)
            for path in paths:
                # This loop allows multiple example files per module
                if path.name.endswith("~"):
                    # Text editor backup: Not interesting.
                    continue
                site = mod.Site(cnt=cnt)
                site.mock_url = str(path)
                # Forces a local GET
                site.enable_test_mode()
                await site.parse()
                # Now validate that the parsed result is as we expect
                json_path = path.with_name(
                    f"{path.stem}{json_compare_extension}"
                )
                json_data = json.loads(site.to_json())

                # If a type is specified for the iterable item, validate the
                # generated content. Pydantic doesn't like validating against
                # 3.11's `TypedDict`, so we skip on that version.
                if (
                    sys.version_info >= (3, 12)
                    and item_type_expectation is not None
                ):
                    type_adapter = TypeAdapter(
                        GenericAlias(list, (item_type_expectation,))
                    )
                    _ = type_adapter.validate_python(
                        list(site), strict=True, extra="forbid"
                    )

                if json_path.is_file():
                    # Compare result with corresponding json file
                    with (
                        json_path.open() as input_file,
                        self.subTest(
                            "Testing example files",
                            json_path=json_path,
                            module_string=module_string,
                        ),
                    ):
                        fixture_json = json.load(input_file)
                        self.assertEqual(
                            len(fixture_json),
                            len(json_data),
                            msg="Fixture and scraped data have different "
                            "lengths: expected %s and scraped %s (%s)"
                            % (
                                len(fixture_json),
                                len(json_data),
                                module_string,
                            ),
                        )
                        for i, _item in enumerate(fixture_json):
                            self.assertEqual(
                                fixture_json[i],
                                json_data[i],
                            )

                else:
                    # Generate corresponding json file if it doesn't
                    # already exist. This should only happen once
                    # when adding a new example html file.
                    warn_generated_compare_file(json_path)
                    json_compare_files_generated.append(str(json_path))
                    with json_path.open("w") as json_example:
                        json.dump(json_data, json_example, indent=2)
            t2 = time.time()
            duration = t2 - t1
            warning_msg = warn_or_crash_slow_parser(t2 - t1)
            if warning_msg:
                num_warnings += 1

            print(f"({num_tests} test(s) in {duration:0.1f} seconds)")

        print(
            f"\n{num_scrapers} scrapers tested successfully against "
            f"{num_example_files} example files, with {num_warnings} "
            "speed warnings."
        )
        if json_compare_files_generated:
            msg = (
                "Generated compare file(s) during test, please review before proceeding. "
                "If the data looks good, run tests again, then be sure to include "
                "the new compare file(s) in your commit: %s"
            )
            self.fail(msg % ", ".join(json_compare_files_generated))
        if num_warnings:
            print(
                "\nAt least one speed warning was triggered during the "
                "tests. If this is due to a slow scraper you wrote, we "
                "suggest attempting to speed it up, as it will be slow "
                "both in production and while running tests. This is "
                "currently a warning, but may raise a failure in the "
                "future as performance requirements are tightened."
            )
        else:
            # Someday, this line of code will be run. That day is not today.
            print(
                "\nNo speed warnings detected. That's great, keep up the "
                "good work!"
            )

    async def test_scrape_opinion_admin_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.opinions.united_states.administrative_agency"
        )

    async def test_scrape_opinion_fed_app_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.opinions.united_states.federal_appellate"
        )

    async def test_scrape_opinion_fed_bankr_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.opinions.united_states.federal_bankruptcy"
        )

    async def test_scrape_opinion_fed_dist_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.opinions.united_states.federal_district"
        )

    async def test_scrape_opinion_fed_special_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.opinions.united_states.federal_special"
        )

    async def test_scrape_opinion_state_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.opinions.united_states.state"
        )

    async def test_scrape_oral_arg_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.oral_args", OralArgumentSiteItem
        )

    async def test_scrape_opinion_territories_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.opinions.united_states.territories"
        )

    async def test_scrape_opinion_attorney_general_example_files(self):
        await self.run_tests_on_module_str(
            "juriscraper.opinions.united_states.attorney_general"
        )
