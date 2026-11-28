"""Command-line interface for converting question-paper PDFs to JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .pdf.answer_key_pdf import generate_answer_key_pdf
from .pdf.blank_answer_sheet_pdf import generate_blank_answer_sheet_pdf
from .pdf.reader import PdfReadError, parse_pdf

def collect_pdfs(paths: list[Path]) -> list[Path]:
    found: list[Path] = []
    for path in paths:
        if path.is_dir():
            found.extend(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")
        elif path.is_file() and path.suffix.lower() == ".pdf":
            found.append(path)
        else:
            print(f"Not found / not a PDF: {path}", file=sys.stderr)
    return sorted(set(found), key=lambda p: str(p).lower())


def load_config(project_dir: Path, config_path: Path) -> dict[str, str]:
    resolved_config = config_path if config_path.is_absolute() else project_dir / config_path
    try:
        config = json.loads(resolved_config.read_text(encoding="utf-8"))
    except OSError as error:
        raise ValueError(f"Could not read config file {resolved_config}: {error}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in config file {resolved_config}: {error}") from error

    input_folder = config.get("input_folder")
    output_folder = config.get("output_folder")
    answer_folder = config.get("answer_folder", "parsed/answer-key")
    input_folder_ocr = config.get("input_folder_ocr", input_folder)
    output_folder_ocr = config.get("output_folder_ocr", "parsed/ocr")
    if not isinstance(input_folder, str) or not input_folder:
        raise ValueError(f"Missing string 'input_folder' in {resolved_config}")
    if not isinstance(output_folder, str) or not output_folder:
        raise ValueError(f"Missing string 'output_folder' in {resolved_config}")
    if not isinstance(answer_folder, str) or not answer_folder:
        raise ValueError(f"Missing string 'answer_folder' in {resolved_config}")
    if not isinstance(input_folder_ocr, str) or not input_folder_ocr:
        raise ValueError(f"Missing string 'input_folder_ocr' in {resolved_config}")
    if not isinstance(output_folder_ocr, str) or not output_folder_ocr:
        raise ValueError(f"Missing string 'output_folder_ocr' in {resolved_config}")
    return {
        "input_folder": input_folder,
        "output_folder": output_folder,
        "answer_folder": answer_folder,
        "input_folder_ocr": input_folder_ocr,
        "output_folder_ocr": output_folder_ocr,
    }


def resolve_project_path(project_dir: Path, value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else project_dir / path


def main() -> int:
    project_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Parse Hindi+English question-paper PDFs into JSON."
    )
    parser.add_argument(
        "inputs", nargs="*", type=Path,
        help="PDF files or folders (overrides input_folder from config)",
    )
    parser.add_argument(
        "-o", "--output", type=Path,
        help="output folder for JSON files (overrides output_folder from config)",
    )
    parser.add_argument(
        "--config", type=Path, default=Path("config") / "paths.json",
        help="JSON config file (default: ./config/paths.json)",
    )
    parser.add_argument(
        "--answer-key-pdf", action="store_true",
        help="create one concise PDF from the configured answer folder instead of parsing question papers",
    )
    parser.add_argument(
        "--answer-key-pdf-output", type=Path,
        help="output PDF path (used with --answer-key-pdf; default: answer-keys.pdf in the configured answer folder)",
    )
    parser.add_argument(
        "--blank-answer-sheet", action="store_true",
        help="create a printable blank multiple-choice answer sheet instead of parsing question papers",
    )
    parser.add_argument(
        "--blank-answer-sheet-output", type=Path,
        help="output PDF path (used with --blank-answer-sheet; default: blank-answer-sheet.pdf)",
    )
    parser.add_argument(
        "--blank-answer-sheet-questions", type=int,
        help="number of questions on the blank answer sheet (default: 150)",
    )
    args = parser.parse_args()

    if args.answer_key_pdf_output is not None and not args.answer_key_pdf:
        parser.error("--answer-key-pdf-output requires --answer-key-pdf")
    if args.blank_answer_sheet_output is not None and not args.blank_answer_sheet:
        parser.error("--blank-answer-sheet-output requires --blank-answer-sheet")
    if args.blank_answer_sheet_questions is not None and not args.blank_answer_sheet:
        parser.error("--blank-answer-sheet-questions requires --blank-answer-sheet")
    if args.answer_key_pdf and args.blank_answer_sheet:
        parser.error("--answer-key-pdf and --blank-answer-sheet cannot be used together")
    if args.blank_answer_sheet:
        if args.inputs or args.output is not None or args.answer_key_pdf_output is not None:
            parser.error("--blank-answer-sheet cannot be combined with parser inputs, --output, or answer-key PDF options")
        output_path = args.blank_answer_sheet_output or Path("blank-answer-sheet.pdf")
        if not output_path.is_absolute():
            output_path = Path.cwd() / output_path
        question_count = (
            args.blank_answer_sheet_questions
            if args.blank_answer_sheet_questions is not None
            else 150
        )
        try:
            page_count = generate_blank_answer_sheet_pdf(
                question_count,
                output_path,
            )
        except (OSError, ValueError) as error:
            print(f"Could not create blank answer sheet: {error}", file=sys.stderr)
            return 1
        print(f"Wrote {question_count} questions across {page_count} pages to {output_path}")
        return 0
    if args.answer_key_pdf:
        if args.inputs or args.output is not None or args.blank_answer_sheet_output is not None:
            parser.error("--answer-key-pdf cannot be combined with parser inputs or --output")
        try:
            config = load_config(project_dir, args.config)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 1
        input_dir = resolve_project_path(project_dir, config["answer_folder"])
        output_path = args.answer_key_pdf_output or input_dir / "answer-keys.pdf"
        if not output_path.is_absolute():
            output_path = Path.cwd() / output_path
        try:
            key_count = generate_answer_key_pdf(input_dir, output_path)
        except (OSError, ValueError) as error:
            print(f"Could not create answer-key PDF: {error}", file=sys.stderr)
            return 1
        print(f"Wrote {key_count} answer keys to {output_path}")
        return 0

    try:
        config = load_config(project_dir, args.config)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    if args.inputs:
        inputs = [p if p.is_absolute() else Path.cwd() / p for p in args.inputs]
    else:
        inputs = [resolve_project_path(project_dir, config["input_folder"])]
    pdf_files = collect_pdfs(inputs)
    if not pdf_files:
        print("No PDF files found.", file=sys.stderr)
        return 1

    if args.output is not None:
        output_dir = args.output if args.output.is_absolute() else Path.cwd() / args.output
    else:
        output_dir = resolve_project_path(project_dir, config["output_folder"])
    output_dir.mkdir(parents=True, exist_ok=True)
    had_errors = False

    for pdf_path in pdf_files:
        try:
            data, warnings = parse_pdf(pdf_path)
        except (OSError, PdfReadError) as error:
            print(f"Could not read {pdf_path}: {error}", file=sys.stderr)
            had_errors = True
            continue
        out_path = output_dir / f"{pdf_path.stem}.json"
        out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{pdf_path.name}: {data['total_questions']} questions -> {out_path}")
        for warning in warnings:
            print(f"  warning: {warning}", file=sys.stderr)

    return 1 if had_errors else 0
