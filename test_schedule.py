import io
import math
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main as menu_app
from schedule import Schedule

ROOT = Path(__file__).resolve().parent
BACKENDS = ("BST", "AVL")
HEADER = "Subject,Catalog,Section,Component,Session,Units,TotEnrl,CapEnrl,Instructor\n"
ROWS = [
    'BIO, 142,D01,DED,8W1,4,22,30,"Abrahams,Shaheem"\n',
    'AIR, 154,01HL,LAB,1,0,14,20,"Scott,Terrence D"\n',
    'BIO, 141,D01,DED,8W1,4,19,30,"Abrahams,Shaheem"\n',
    'BIO, 141,D01,LEC,DYN,3,1,5,"Other,Person"\n',  # repeated key
    'CHM, 111,01WL,LAB,8W1,0,6,24,"Crowley,Pamela K"\n',
    'BIO, 1410,D01,DED,8W1,4,5,30,"Zahn,Kim"\n',
]


def write_csv(text):
    handle, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(handle, "w", newline="", encoding="utf-8-sig") as file:
        file.write(text)
    return path


class FixtureCase(unittest.TestCase):
    def setUp(self):
        self.path = write_csv(HEADER + "".join(ROWS))
        self.addCleanup(os.remove, self.path)
        self.schedules = {}
        for name in BACKENDS:
            schedule = Schedule(name)
            schedule.load_csv(self.path)
            self.schedules[name] = schedule


class TestLoading(FixtureCase):
    def test_unique_keys_counted_not_csv_rows(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(len(schedule), 5)  # 6 rows, 1 repeated key

    def test_repeated_key_skipped_and_first_record_kept(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(len(schedule.warnings), 1)
                self.assertIn("Repeated key", schedule.warnings[0])
                self.assertEqual(schedule.get_section("BIO", "141", "D01").component, "DED")

    def test_leading_zeros_and_stripped_catalog(self):
        item = self.schedules["BST"].get_section("AIR", "154", "01HL")
        self.assertEqual(item.section, "01HL")
        self.assertEqual(item.catalog, "154")
        self.assertEqual(item.units, 0)

    def test_missing_file_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            Schedule("BST").load_csv("no_such_file.csv")

    def test_missing_column_raises_value_error(self):
        path = write_csv("Subject,Catalog\nBIO,141\n")
        self.addCleanup(os.remove, path)
        with self.assertRaises(ValueError):
            Schedule("AVL").load_csv(path)

    def test_malformed_row_skipped_and_reported(self):
        path = write_csv(HEADER + 'BIO, 141,D01,DED,8W1,four,1,2,"A,B"\n')
        self.addCleanup(os.remove, path)
        schedule = Schedule("AVL")
        self.assertEqual(schedule.load_csv(path), 0)
        self.assertIn("Line 2 skipped", schedule.warnings[0])

    def test_unknown_backend_rejected(self):
        with self.assertRaises(ValueError):
            Schedule("HASH")


class TestSearching(FixtureCase):
    def sections(self, schedule, **criteria):
        return [i.get_key() for i in schedule.search(**criteria)]

    def test_exact_lookup_found_and_missing(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(schedule.get_section("bio", "142", "d01").instructor, "Abrahams,Shaheem")
                self.assertIsNone(schedule.get_section("BIO", "999", "D01"))

    def test_subject_only_equality_and_key_order(self):
        expected = [("BIO", "141", "D01"), ("BIO", "1410", "D01"), ("BIO", "142", "D01")]
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(self.sections(schedule, subject="bio"), expected)

    def test_catalog_is_equality_not_prefix(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(
                    self.sections(schedule, subject="BIO", catalog="141"),
                    [("BIO", "141", "D01")],
                )

    def test_section_only(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(self.sections(schedule, section="01hl"), [("AIR", "154", "01HL")])

    def test_surname_and_combined_filters(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(len(schedule.search(surname="ABRAHAMS")), 2)
                self.assertEqual(
                    self.sections(schedule, subject="BIO", catalog="142", surname="abrahams"),
                    [("BIO", "142", "D01")],
                )

    def test_no_match_gives_empty_list(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(schedule.search(subject="XYZ"), [])

    def test_blank_search_rejected(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                with self.assertRaises(ValueError):
                    schedule.search("", " ", "", "")


class TestBackendParity(FixtureCase):
    def test_same_keys_values_and_order_after_equivalent_loading(self):
        self.assertEqual(self.schedules["BST"].get_all(), self.schedules["AVL"].get_all())

    def test_same_search_results(self):
        for criteria in ({"subject": "BIO"}, {"surname": "zahn"}, {"section": "D01"}):
            with self.subTest(criteria=criteria):
                self.assertEqual(
                    self.schedules["BST"].search(**criteria),
                    self.schedules["AVL"].search(**criteria),
                )


class TestSuppliedCsv(unittest.TestCase):
    """Integration checks on the full courses_2023.csv."""

    @classmethod
    def setUpClass(cls):
        cls.schedules = {}
        for name in BACKENDS:
            schedule = Schedule(name)
            schedule.load_csv(ROOT / "courses_2023.csv")
            cls.schedules[name] = schedule

    def test_521_rows_give_509_unique_keys_with_12_warnings(self):
        for name, schedule in self.schedules.items():
            with self.subTest(tree=name):
                self.assertEqual(len(schedule), 509)
                self.assertEqual(len(schedule.get_all()), 509)
                self.assertEqual(len(schedule.warnings), 12)

    def test_both_backends_hold_identical_data(self):
        self.assertEqual(self.schedules["BST"].get_all(), self.schedules["AVL"].get_all())

    def test_known_row(self):
        item = self.schedules["AVL"].get_section("AIR", "154", "01HL")
        self.assertEqual(item.instructor, "Scott,Terrence D")
        self.assertEqual((item.units, item.tot_enrl, item.cap_enrl), (0, 14, 20))

    def test_ordered_listing_is_sorted_by_key(self):
        keys = [i.get_key() for i in self.schedules["BST"].get_all()]
        self.assertEqual(keys, sorted(keys))

    def test_avl_height_is_logarithmic_and_not_taller_than_bst(self):
        avl = self.schedules["AVL"].height()
        bst = self.schedules["BST"].height()
        self.assertLessEqual(avl, math.ceil(1.45 * math.log2(509 + 2)))
        self.assertLessEqual(avl, bst)


class TestMenu(FixtureCase):
    def run_menu(self, inputs, backend="BST"):
        buffer = io.StringIO()
        with patch("builtins.input", side_effect=inputs), redirect_stdout(buffer):
            menu_app.run_menu(self.schedules[backend], self.path)
        return buffer.getvalue()

    def test_successful_search_and_exit(self):
        output = self.run_menu(["3", "BIO", "141", "", "0"])
        self.assertIn("Total results: 1", output)
        self.assertIn("Abrahams,Shaheem", output)
        self.assertIn("[active tree: BST]", output)
        self.assertIn("Goodbye.", output)

    def test_no_match_and_invalid_choice(self):
        output = self.run_menu(["xyz", "4", "nobody", "0"])
        self.assertIn("'xyz' is not a valid choice", output)
        self.assertIn("No matching courses found.", output)

    def test_display_all_lists_every_unique_section(self):
        output = self.run_menu(["1", "0"])
        self.assertIn("Total results: 5", output)

    def test_switch_tree_and_show_height(self):
        output = self.run_menu(["7", "6", "7", "0"])
        self.assertIn("BST tree: 5 unique sections, height", output)
        self.assertIn("Now using the AVL tree.", output)
        self.assertIn("AVL tree: 5 unique sections, height", output)
        self.assertIn("[active tree: AVL]", output)

    def test_choose_backend_prompt(self):
        with patch("builtins.input", side_effect=["9", "2"]), redirect_stdout(io.StringIO()):
            self.assertEqual(menu_app.choose_backend(), "AVL")

    def test_missing_file_gives_friendly_message(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            result = menu_app.load_schedule("BST", "missing.csv")
        self.assertIsNone(result)
        self.assertIn("Could not find the schedule file", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
