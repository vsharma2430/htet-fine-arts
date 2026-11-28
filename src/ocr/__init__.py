"""OCR extraction for scanned question-paper PDFs."""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path
import sys

import pymupdf
from PIL import Image
import pytesseract

from ..cli import collect_pdfs, load_config, resolve_project_path


class OCRExtractionError(Exception):
    """Raised when a PDF cannot be rendered or recognized by Tesseract."""


def extract_text(
    pdf_path: str | Path,
    *,
    language: str = "eng+hin",
    dpi: int = 300,
) -> str:
    """Render each PDF page and return its OCR text in page order."""
    source = Path(pdf_path)
    if not source.is_file():
        raise FileNotFoundError(f"PDF not found: {source}")
    if dpi <= 0:
        raise ValueError("DPI must be a positive integer")
    if not language.strip():
        raise ValueError("OCR language cannot be empty")

    try:
        document = pymupdf.open(source)
    except (pymupdf.FileDataError, pymupdf.EmptyFileError) as error:
        raise OCRExtractionError(f"Could not open PDF {source}: {error}") from error

    page_text: list[str] = []
    with document:
        for page_number, page in enumerate(document, start=1):
            image_bytes = page.get_pixmap(dpi=dpi).tobytes("png")
            with Image.open(BytesIO(image_bytes)) as image:
                try:
                    text = pytesseract.image_to_string(image, lang=language)
                except pytesseract.TesseractNotFoundError as error:
                    raise OCRExtractionError(
                        "Tesseract is not installed or is not on PATH. "
                        "Install the Tesseract OCR engine to use this command."
                    ) from error
                except pytesseract.TesseractError as error:
                    raise OCRExtractionError(
                        f"Tesseract failed on page {page_number}: {error}"
                    ) from error
            page_text.append(text.strip())

    return "\n\n".join(page_text)


def main() -> int:
    project_dir = Path(__file__).resolve().parent.parent.parent
    parser = argparse.ArgumentParser(
        description="Extract OCR text from scanned question-paper PDFs."
    )
    parser.add_argument(
        "inputs",
        nargs="*",
        type=Path,
        help="PDF files or folders (overrides input_folder_ocr from config)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="output folder (overrides output_folder_ocr from config)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config") / "paths.json",
        help="JSON config file (default: ./config/paths.json)",
    )
    parser.add_argument(
        "--language",
        default="eng+hin",
        help="Tesseract language code(s), e.g. eng, hin, or eng+hin (default: eng+hin)",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="PDF rendering resolution (default: 300)",
    )
    args = parser.parse_args()

    try:
        config = load_config(project_dir, args.config)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    inputs = (
        [path if path.is_absolute() else Path.cwd() / path for path in args.inputs]
        if args.inputs
        else [resolve_project_path(project_dir, config["input_folder_ocr"])]
    )
    pdf_files = collect_pdfs(inputs)
    if not pdf_files:
        print("No PDF files found.", file=sys.stderr)
        return 1

    output_dir = (
        args.output if args.output is not None
        else resolve_project_path(project_dir, config["output_folder_ocr"])
    )
    if not output_dir.is_absolute():
        output_dir = Path.cwd() / output_dir
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        print(f"Could not create OCR output folder {output_dir}: {error}", file=sys.stderr)
        return 1

    had_errors = False
    for pdf_path in pdf_files:
        output_path = output_dir / f"{pdf_path.stem}.txt"
        try:
            text = extract_text(pdf_path, language=args.language, dpi=args.dpi)
            output_path.write_text(text + ("\n" if text else ""), encoding="utf-8")
        except (OSError, ValueError, OCRExtractionError) as error:
            print(f"Could not OCR {pdf_path}: {error}", file=sys.stderr)
            had_errors = True
            continue
        print(f"{pdf_path.name}: OCR text -> {output_path}")

    return 1 if had_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
