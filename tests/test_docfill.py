import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from docfill.cli import main
from docfill.core import DocfillError, check_fields, fill, find_placeholders, safe_filename


class TestFill(unittest.TestCase):
    def test_basic_fill(self):
        self.assertEqual(fill("Hi {{name}}!", {"name": "Sam"}), "Hi Sam!")

    def test_whitespace_and_repeats(self):
        self.assertEqual(fill("{{ name }} / {{name}}", {"name": "Sam"}), "Sam / Sam")

    def test_non_string_values(self):
        self.assertEqual(fill("Total: {{total}}", {"total": 42}), "Total: 42")

    def test_missing_field_raises_and_names_it(self):
        with self.assertRaises(DocfillError) as ctx:
            fill("{{a}} {{b}}", {"a": "1"})
        self.assertIn("b", str(ctx.exception))

    def test_find_placeholders_dedupes_in_order(self):
        self.assertEqual(find_placeholders("{{b}}{{a}}{{b}}"), ["b", "a"])

    def test_check_fields_missing_and_extra(self):
        missing, extra = check_fields("{{a}} {{b}}", {"a": "1", "c": "2"})
        self.assertEqual(missing, ["b"])
        self.assertEqual(extra, ["c"])

    def test_safe_filename(self):
        self.assertEqual(safe_filename("Priya Sharma"), "Priya-Sharma")
        self.assertEqual(safe_filename("  ../etc/passwd "), "etc-passwd")


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "t.md").write_text("Hello {{name}}, role: {{role}}.\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_json_fill_to_file(self):
        (self.dir / "d.json").write_text('{"name": "Sam", "role": "Architect"}')
        out = self.dir / "out.md"
        self.assertEqual(main([str(self.dir / "t.md"), str(self.dir / "d.json"),
                               "-o", str(out)]), 0)
        self.assertEqual(out.read_text(), "Hello Sam, role: Architect.\n")

    def test_batch_csv_one_file_per_row(self):
        (self.dir / "d.csv").write_text("name,role\nSam,Architect\nJo,Engineer\n")
        out_dir = self.dir / "out"
        code = main([str(self.dir / "t.md"), str(self.dir / "d.csv"), "--batch",
                     "--out-dir", str(out_dir), "--name-field", "name"])
        self.assertEqual(code, 0)
        self.assertEqual((out_dir / "Sam.md").read_text(), "Hello Sam, role: Architect.\n")
        self.assertEqual((out_dir / "Jo.md").read_text(), "Hello Jo, role: Engineer.\n")

    def test_check_mode_flags_missing(self):
        (self.dir / "d.json").write_text('{"name": "Sam"}')
        self.assertEqual(main([str(self.dir / "t.md"), str(self.dir / "d.json"),
                               "--check"]), 1)

    def test_missing_template_is_clean_error(self):
        (self.dir / "d.json").write_text("{}")
        self.assertEqual(main([str(self.dir / "nope.md"), str(self.dir / "d.json")]), 2)


if __name__ == "__main__":
    unittest.main()
