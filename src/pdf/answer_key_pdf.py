"""Create a compact PDF containing all parsed answer keys."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

_OPTION_LABELS = {1: "A", 2: "B", 3: "C", 4: "D"}
_MARGIN = 30
_COLUMNS = 10
_FONT = "Helvetica"


def _wrapped_lines(text: str, max_width: float, font_size: float) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and stringWidth(candidate, _FONT, font_size) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def _option_text(option: Any, source_file: str, number: Any) -> str:
    if option is None:
        return "-"
    values = option if isinstance(option, list) else [option]
    if not values or any(type(value) is not int or value not in _OPTION_LABELS for value in values):
        raise ValueError(f"Invalid option for question {number} in {source_file}: {option!r}")
    return "/".join(_OPTION_LABELS[value] for value in values)


def _load_keys(input_dir: Path) -> list[dict[str, Any]]:
    files = sorted(input_dir.glob("*.json"), key=lambda path: path.name.lower())
    if not files:
        raise ValueError(f"No answer-key JSON files found in {input_dir}")

    keys = []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(f"Invalid JSON in {path}: {error}") from error
        if not isinstance(data, dict) or not isinstance(data.get("answers"), list):
            raise ValueError(f"Expected an object with an answers array in {path}")
        if any(not isinstance(answer, dict) for answer in data["answers"]):
            raise ValueError(f"Invalid answer entry in {path}")
        keys.append(data)
    return keys


def _draw_key(canvas: Canvas, data: dict[str, Any], page_number: int) -> None:
    page_width, page_height = A4
    content_width = page_width - 2 * _MARGIN
    source_file = str(data.get("source_file", "unknown"))
    answers = data["answers"]
    review_questions = data.get("review_questions", [])
    if not isinstance(review_questions, list) or any(
        type(number) is not int for number in review_questions
    ):
        raise ValueError(f"Invalid review_questions in {source_file}")
    reviewed_questions = set(review_questions)
    row_count = math.ceil(len(answers) / _COLUMNS)

    canvas.setFillColor(colors.HexColor("#18324b"))
    canvas.setFont("Helvetica-Bold", 16)
    year = data.get("year", "Unknown")
    level = data.get("level", "?")
    set_name = data.get("set", "?")
    canvas.drawString(_MARGIN, page_height - 38, f"HTET {year} | Level {level} | Set {set_name}")

    canvas.setFillColor(colors.HexColor("#444444"))
    canvas.setFont(_FONT, 8)
    source = str(data.get("answer_source", "Source not specified"))
    source_lines = _wrapped_lines(f"Source: {source}", content_width, 8)
    y = page_height - 54
    for line in source_lines:
        canvas.drawString(_MARGIN, y, line)
        y -= 10
    canvas.setFont("Helvetica-Bold", 8)
    canvas.drawString(_MARGIN, y - 1, "? = uncertain; see question notes below.")

    grid_top = y - 13
    cell_width = content_width / _COLUMNS
    cell_height = min(25, (grid_top - 290) / max(row_count, 1))
    if cell_height < 12:
        raise ValueError(f"Too many answers to fit on one page for {source_file}")
    grid_bottom = grid_top - row_count * cell_height

    note_entries = []
    answer_numbers = set()
    for index, answer in enumerate(answers):
        number = answer.get("number", index + 1)
        answer_numbers.add(number)
        note = answer.get("note")
        if note is not None and not isinstance(note, str):
            raise ValueError(f"Invalid note for question {number} in {source_file}")
        note_text = note.strip() if isinstance(note, str) else ""
        uncertain = bool(note_text) or number in reviewed_questions
        if uncertain:
            note_entries.append((number, note_text or "Flagged for review."))
        option_text = _option_text(answer.get("option"), source_file, number)
        label = f"{number}: {option_text}{'?' if uncertain else ''}"
        row, column = divmod(index, _COLUMNS)
        x = _MARGIN + column * cell_width
        top = grid_top - row * cell_height
        bottom = top - cell_height

        if uncertain:
            canvas.setFillColor(colors.HexColor("#fff1cc"))
            canvas.rect(x, bottom, cell_width, cell_height, stroke=0, fill=1)
        canvas.setStrokeColor(colors.HexColor("#aab4bd"))
        canvas.setLineWidth(0.35)
        canvas.rect(x, bottom, cell_width, cell_height, stroke=1, fill=0)
        canvas.setFillColor(colors.HexColor("#9a4f00") if uncertain else colors.HexColor("#222222"))
        canvas.setFont("Helvetica-Bold" if uncertain else _FONT, 7)
        canvas.drawCentredString(x + cell_width / 2, bottom + (cell_height - 7) / 2 + 1, label)

    note_entries.extend(
        (number, "Flagged for review.")
        for number in sorted(reviewed_questions - answer_numbers)
    )
    notes_y = grid_bottom - 17
    if note_entries:
        canvas.setFillColor(colors.HexColor("#18324b"))
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(_MARGIN, notes_y, "Uncertain answers")
        notes_y -= 13
        canvas.setFillColor(colors.HexColor("#333333"))
        canvas.setFont(_FONT, 7)
        for number, note in note_entries:
            lines = _wrapped_lines(f"Q{number}? {note}", content_width, 7)
            for line in lines:
                if notes_y < 35:
                    raise ValueError(f"Too many uncertainty notes to fit on one page for {source_file}")
                canvas.drawString(_MARGIN, notes_y, line)
                notes_y -= 9

    canvas.setStrokeColor(colors.HexColor("#d0d5da"))
    canvas.line(_MARGIN, 25, page_width - _MARGIN, 25)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.setFont(_FONT, 7)
    canvas.drawString(_MARGIN, 14, f"{source_file} | Answer key — verify before use")
    canvas.drawRightString(page_width - _MARGIN, 14, str(page_number))
    canvas.showPage()


def generate_answer_key_pdf(input_dir: Path, output_path: Path) -> int:
    """Write all JSON answer keys from ``input_dir`` to a single PDF."""
    keys = _load_keys(input_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    canvas = Canvas(str(output_path), pagesize=A4, pageCompression=1)
    canvas.setTitle("HTET Answer Keys")
    canvas.setAuthor("HTET answer-key collection")
    for page_number, data in enumerate(keys, start=1):
        _draw_key(canvas, data, page_number)
    canvas.save()
    return len(keys)
