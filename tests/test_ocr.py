import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.ocr import extract_text


class OCRTests(unittest.TestCase):
    def test_extract_text_renders_pages_and_joins_page_text(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            pdf_path = Path(temporary_directory) / "scanned.pdf"
            pdf_path.write_bytes(b"%PDF")
            pages = [MagicMock(), MagicMock()]
            document = MagicMock()
            document.__iter__.return_value = pages
            image = MagicMock()
            image.__enter__.return_value = image
            pixmap = MagicMock()
            pixmap.tobytes.return_value = b"png"
            for page in pages:
                page.get_pixmap.return_value = pixmap
            tess = MagicMock(side_effect=[" first page \n", "second page"])
            with (
                patch("src.ocr.pymupdf.open", return_value=document),
                patch("src.ocr.Image.open", return_value=image),
                patch("src.ocr.pytesseract.image_to_string", tess),
            ):
                text = extract_text(pdf_path, language="eng+hin", dpi=250)

            self.assertEqual(text, "first page\n\nsecond page")
            self.assertEqual(tess.call_count, 2)
            self.assertTrue(all(call.kwargs["lang"] == "eng+hin" for call in tess.call_args_list))
            self.assertTrue(all(page.get_pixmap.call_args.kwargs["dpi"] == 250 for page in pages))

    def test_extract_text_rejects_missing_pdf_and_invalid_dpi(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_pdf = Path(temporary_directory) / "missing.pdf"
            with self.assertRaises(FileNotFoundError):
                extract_text(missing_pdf)

            pdf_path = Path(temporary_directory) / "scanned.pdf"
            pdf_path.write_bytes(b"%PDF")
            with self.assertRaisesRegex(ValueError, "positive"):
                extract_text(pdf_path, dpi=0)

    def test_extract_text_handles_empty_pages(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            pdf_path = Path(temporary_directory) / "scanned.pdf"
            pdf_path.write_bytes(b"%PDF")
            document = MagicMock()
            document.__iter__.return_value = [MagicMock()]
            document.__iter__.return_value[0].get_pixmap.return_value.tobytes.return_value = b"png"
            image = MagicMock()
            image.__enter__.return_value = image

            with (
                patch("src.ocr.pymupdf.open", return_value=document),
                patch("src.ocr.Image.open", return_value=image),
                patch("src.ocr.pytesseract.image_to_string", return_value="  \n"),
            ):
                text = extract_text(pdf_path)

            self.assertEqual(text, "")


if __name__ == "__main__":
    unittest.main()
