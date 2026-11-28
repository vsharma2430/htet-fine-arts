import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfReader

from src.answer_key_pdf import generate_answer_key_pdf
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
                    "answers": [
                        {"number": 1, "option": 2, "note": "Pattern is unclear."},
                        {"number": 2, "option": None, "note": "No option is supported."},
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
            self.assertIn("Q1? Pattern is unclear.", page_text)
            self.assertIn("Q2? No option is supported.", page_text)


if __name__ == "__main__":
    unittest.main()
