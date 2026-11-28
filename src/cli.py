"""Command-line interface for converting question-paper PDFs to JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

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
    if not isinstance(input_folder, str) or not input_folder:
        raise ValueError(f"Missing string 'input_folder' in {resolved_config}")
    if not isinstance(output_folder, str) or not output_folder:
        raise ValueError(f"Missing string 'output_folder' in {resolved_config}")
    return {"input_folder": input_folder, "output_folder": output_folder}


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
    args = parser.parse_args()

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
