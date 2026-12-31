import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.cli import collect_pdfs, load_config


class CliTests(unittest.TestCase):
    def test_collect_pdfs_deduplicates_and_sorts_case_insensitively(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "b.PDF").write_bytes(b"%PDF")
            (root / "a.pdf").write_bytes(b"%PDF")
            (root / "notes.txt").write_text("not a PDF", encoding="utf-8")

            found = collect_pdfs([root, root / "a.pdf"])

            self.assertEqual(
                [path.name for path in found],
                ["a.pdf", "b.PDF"],
            )

    def test_collect_pdfs_ignores_missing_paths(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)

            with patch("builtins.print") as print_mock:
                found = collect_pdfs([root / "missing.pdf"])

            self.assertEqual(found, [])
            print_mock.assert_called_once()

    def test_load_config_applies_answer_folder_default(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            config_path = root / "paths.json"
            config_path.write_text(
                json.dumps({
                    "input_folder": "questions",
                    "output_folder": "parsed",
                }),
                encoding="utf-8",
            )

            config = load_config(root, config_path)

            self.assertEqual(config["answer_folder"], "parsed/answer-key")
            self.assertEqual(config["input_folder_ocr"], "questions")
            self.assertEqual(config["output_folder_ocr"], "parsed/ocr")

    def test_load_config_reads_ocr_folders(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            config_path = root / "paths.json"
            config_path.write_text(
                json.dumps({
                    "input_folder": "questions",
                    "output_folder": "parsed",
                    "input_folder_ocr": "scanned",
                    "output_folder_ocr": "ocr-output",
                }),
                encoding="utf-8",
            )

            config = load_config(root, config_path)

            self.assertEqual(config["input_folder_ocr"], "scanned")
            self.assertEqual(config["output_folder_ocr"], "ocr-output")

    def test_load_config_rejects_missing_required_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            config_path = root / "paths.json"
            config_path.write_text(
                json.dumps({"input_folder": "questions"}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Missing string 'output_folder'"):
                load_config(root, config_path)

    def test_load_config_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            config_path = root / "paths.json"
            config_path.write_text("{not json", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Invalid JSON"):
                load_config(root, config_path)

    def test_collect_pdfs_handles_nested_files_and_relative_sorting(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            nested = root / "nested"
            nested.mkdir()
            (root / "Z.pdf").write_bytes(b"%PDF")
            (nested / "a.pdf").write_bytes(b"%PDF")
            (nested / "ignored.PdF.txt").write_text("not a PDF", encoding="utf-8")

            found = collect_pdfs([root])

            self.assertEqual(
                [path.name for path in found],
                ["a.pdf", "Z.pdf"],
            )


if __name__ == "__main__":
    unittest.main()
