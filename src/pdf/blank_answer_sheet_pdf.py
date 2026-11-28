"""Create a printable blank multiple-choice answer sheet."""

from __future__ import annotations

import math
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

_MARGIN = 24
_COLUMNS = 3
_QUESTIONS_PER_COLUMN = 50
_QUESTIONS_PER_PAGE = _COLUMNS * _QUESTIONS_PER_COLUMN
_ROW_HEIGHT = 10.7
_OPTIONS = ("A", "B", "C", "D")


def _draw_header(canvas: Canvas, page_number: int) -> float:
    page_width, page_height = A4
    canvas.setFillColor(colors.HexColor("#18324b"))
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawCentredString(page_width / 2, page_height - 25, "HTET — OMR Answer Sheet")

    canvas.setFillColor(colors.HexColor("#222222"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(_MARGIN, page_height - 45, "Name:")
    canvas.line(54, page_height - 47, 270, page_height - 47)
    canvas.drawString(285, page_height - 45, "Roll No:")
    canvas.line(326, page_height - 47, page_width - _MARGIN, page_height - 47)

    canvas.drawString(_MARGIN, page_height - 64, "Level:")
    canvas.line(52, page_height - 66, 110, page_height - 66)
    canvas.drawString(125, page_height - 64, "Set:")
    canvas.line(148, page_height - 66, 195, page_height - 66)
    canvas.drawString(210, page_height - 64, "Date:")
    canvas.line(236, page_height - 66, 315, page_height - 66)
    canvas.drawString(330, page_height - 64, "Sign:")
    canvas.line(358, page_height - 66, page_width - _MARGIN, page_height - 66)

    canvas.setFont("Helvetica-Oblique", 7)
    canvas.drawString(_MARGIN, page_height - 82, "Darken one circle completely for each question.")
    canvas.setStrokeColor(colors.HexColor("#c4ccd3"))
    canvas.line(_MARGIN, 20, page_width - _MARGIN, 20)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.setFont("Helvetica", 6)
    canvas.drawRightString(page_width - _MARGIN, 10, f"Page {page_number}")
    return page_height - 94


def _draw_question(
    canvas: Canvas,
    question_number: int,
    x: float,
    top: float,
    column_width: float,
) -> None:
    center_y = top - _ROW_HEIGHT / 2
    canvas.setStrokeColor(colors.HexColor("#d9dee3"))
    canvas.setLineWidth(0.35)
    canvas.line(x, top - _ROW_HEIGHT, x + column_width, top - _ROW_HEIGHT)

    canvas.setFillColor(colors.HexColor("#222222"))
    canvas.setFont("Helvetica-Bold", 7)
    canvas.drawRightString(x + 25, center_y - 2.2, f"{question_number}.")

    option_start = x + 30
    option_spacing = (column_width - 34) / len(_OPTIONS)
    for index, option in enumerate(_OPTIONS):
        option_x = option_start + index * option_spacing
        canvas.setFont("Helvetica", 6.8)
        canvas.drawString(option_x, center_y - 2.1, option)
        canvas.setStrokeColor(colors.HexColor("#4f5b66"))
        canvas.circle(option_x + 12, center_y, 3.2, stroke=1, fill=0)


def generate_blank_answer_sheet_pdf(question_count: int, output_path: Path) -> int:
    """Write a printable answer sheet and return the number of pages created."""
    if type(question_count) is not int or question_count < 1:
        raise ValueError("Question count must be a positive integer")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    page_count = math.ceil(question_count / _QUESTIONS_PER_PAGE)
    page_width, _ = A4
    content_width = page_width - 2 * _MARGIN
    column_width = content_width / _COLUMNS

    canvas = Canvas(str(output_path), pagesize=A4, pageCompression=1)
    canvas.setTitle("HTET Blank Answer Sheet")
    canvas.setAuthor("HTET question-paper collection")

    for page_number in range(1, page_count + 1):
        grid_top = _draw_header(canvas, page_number)
        grid_bottom = grid_top - _QUESTIONS_PER_COLUMN * _ROW_HEIGHT
        canvas.setStrokeColor(colors.HexColor("#aeb7bf"))
        canvas.setLineWidth(0.6)
        for column in range(1, _COLUMNS):
            divider_x = _MARGIN + column * column_width
            canvas.line(divider_x, grid_bottom, divider_x, grid_top)
        first_question = (page_number - 1) * _QUESTIONS_PER_PAGE + 1
        last_question = min(first_question + _QUESTIONS_PER_PAGE - 1, question_count)
        for question_number in range(first_question, last_question + 1):
            column = (question_number - first_question) // _QUESTIONS_PER_COLUMN
            row = (question_number - first_question) % _QUESTIONS_PER_COLUMN
            x = _MARGIN + column * column_width
            top = grid_top - row * _ROW_HEIGHT
            _draw_question(canvas, question_number, x, top, column_width)
        canvas.showPage()

    canvas.save()
    return page_count
