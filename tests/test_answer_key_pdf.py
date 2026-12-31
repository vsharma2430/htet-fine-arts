import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfReader

from src.pdf.answer_key_pdf import generate_answer_key_pdf
from src.pdf.blank_answer_sheet_pdf import generate_blank_answer_sheet_pdf
from src.cli import load_config, main


class AnswerKeyPdfTests(unittest.TestCase):
    def test_load_config_uses_answer_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            config_path = root / "paths.json"
            config_path.write_text(
                json.dumps({
                    "input_folder": "questions",
                    "output_folder": "parsed",
                    "answer_folder": "keys",
                }),
                encoding="utf-8",
            )

            config = load_config(root, config_path)

            self.assertEqual(config["answer_folder"], "keys")

    def test_cli_reads_keys_from_configured_answer_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_dir = root / "custom-keys"
            input_dir.mkdir()
            (input_dir / "2024-2-A.json").write_text(
                json.dumps({
                    "year": "2024",
                    "level": "2",
                    "set": "A",
                    "answers": [{"number": 1, "option": 2}],
                }),
                encoding="utf-8",
            )
            config_path = root / "paths.json"
            config_path.write_text(
                json.dumps({
                    "input_folder": "questions",
                    "output_folder": "parsed",
                    "answer_folder": str(input_dir),
                }),
                encoding="utf-8",
            )
            output_path = root / "answer-keys.pdf"

            with patch.object(
                sys,
                "argv",
                [
                    "main.py",
                    "--answer-key-pdf",
                    "--config",
                    str(config_path),
                    "--answer-key-pdf-output",
                    str(output_path),
                ],
            ):
                exit_code = main()

            self.assertEqual(exit_code, 0)
            self.assertTrue(output_path.is_file())

    def test_notes_are_marked_as_uncertain_and_included(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_dir = root / "keys"
            input_dir.mkdir()
            (input_dir / "2024-2-A.json").write_text(
                json.dumps({
                    "source_file": "2024-2-A.json",
                    "year": "2024",
                    "level": "2",
                    "set": "A",
                    "answer_source": "AI-generated",
                    "review_questions": [1, 3],
                    "answers": [
                        {"number": 1, "option": 2, "note": "Pattern is unclear."},
                        {"number": 2, "option": None, "note": "No option is supported."},
                        {"number": 3, "option": 4},
                    ],
                }),
                encoding="utf-8",
            )
            output_path = root / "answer-keys.pdf"

            count = generate_answer_key_pdf(input_dir, output_path)

            self.assertEqual(count, 1)
            page_text = PdfReader(output_path).pages[0].extract_text()
            self.assertIn("1: B?", page_text)
            self.assertIn("2: -?", page_text)
            self.assertIn("3: D?", page_text)
            self.assertIn("Q1? Pattern is unclear.", page_text)
            self.assertIn("Q2? No option is supported.", page_text)
            self.assertIn("Q3? Flagged for review.", page_text)

    def test_blank_answer_sheet_contains_question_numbers_and_paginates(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "nested" / "blank-sheet.pdf"

            page_count = generate_blank_answer_sheet_pdf(81, output_path)

            self.assertEqual(page_count, 1)
            pages = PdfReader(output_path).pages
            self.assertEqual(len(pages), 1)
            first_page_text = pages[0].extract_text()
            self.assertIn("Name:", first_page_text)
            self.assertIn("1.", first_page_text)
            self.assertIn("80.", first_page_text)
            self.assertIn("81.", first_page_text)
            self.assertNotIn("82.", first_page_text)

    def test_blank_answer_sheet_splits_longer_question_counts(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "blank-sheet.pdf"

            page_count = generate_blank_answer_sheet_pdf(151, output_path)

            self.assertEqual(page_count, 2)
            pages = PdfReader(output_path).pages
            self.assertEqual(len(pages), 2)
            self.assertIn("150.", pages[0].extract_text())
            self.assertIn("151.", pages[1].extract_text())

    def test_blank_answer_sheet_cli_uses_default_question_count(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "blank-sheet.pdf"
            with patch.object(
                sys,
                "argv",
                ["main.py", "--blank-answer-sheet", "--blank-answer-sheet-output", str(output_path)],
            ):
                exit_code = main()

            self.assertEqual(exit_code, 0)
            self.assertEqual(len(PdfReader(output_path).pages), 1)

    def test_blank_answer_sheet_requires_positive_question_count(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            with self.assertRaisesRegex(ValueError, "positive integer"):
                generate_blank_answer_sheet_pdf(0, Path(temporary_directory) / "sheet.pdf")

    def test_answer_key_pdf_supports_multiple_options(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_dir = Path(temporary_directory) / "keys"
            input_dir.mkdir()
            (input_dir / "2024-1-A.json").write_text(
                json.dumps({
                    "year": "2024",
                    "level": "1",
                    "set": "A",
                    "answers": [{"number": 1, "option": [1, 3]}],
                }),
                encoding="utf-8",
            )
            output_path = Path(temporary_directory) / "answer-keys.pdf"

            count = generate_answer_key_pdf(input_dir, output_path)

            self.assertEqual(count, 1)
            page_text = PdfReader(output_path).pages[0].extract_text()
            self.assertIn("1: A/C", page_text)

    def test_answer_key_pdf_rejects_missing_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_dir = Path(temporary_directory) / "missing"

            with self.assertRaisesRegex(ValueError, "No answer-key JSON files"):
                generate_answer_key_pdf(input_dir, input_dir / "answer-keys.pdf")

    def test_answer_key_pdf_rejects_invalid_json_and_option(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_dir = Path(temporary_directory) / "keys"
            input_dir.mkdir()
            (input_dir / "bad.json").write_text("{invalid", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Invalid JSON"):
                generate_answer_key_pdf(input_dir, input_dir / "answer-keys.pdf")

        with tempfile.TemporaryDirectory() as temporary_directory:
            input_dir = Path(temporary_directory) / "keys"
            input_dir.mkdir()
            (input_dir / "bad.json").write_text(
                json.dumps({"answers": [{"number": 1, "option": 5}]}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Invalid option"):
                generate_answer_key_pdf(input_dir, input_dir / "answer-keys.pdf")

    def test_answer_key_pdf_rejects_invalid_review_questions(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_dir = Path(temporary_directory) / "keys"
            input_dir.mkdir()
            (input_dir / "bad.json").write_text(
                json.dumps({"answers": [], "review_questions": ["1"]}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Invalid review_questions"):
                generate_answer_key_pdf(input_dir, input_dir / "answer-keys.pdf")


if __name__ == "__main__":
    unittest.main()
