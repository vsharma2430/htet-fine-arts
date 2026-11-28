# Developer Documentation

This document describes setup and development for the HTET question-paper parser. For revision notes, see [Revision notes](../parsed/revision/README.md).

## Requirements

- Python 3.10 or newer
- Dependencies in [`requirements.txt`](../requirements.txt): `pypdf`, `fonttools`, `reportlab`, `pymupdf`, `pytesseract`, and `Pillow`
- The OCR command also requires the Tesseract OCR executable and language data for the requested languages (`eng` and `hin` by default)

## Installation

```bash
git clone <repository-url>
cd pyq
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Install the native Tesseract engine separately. On macOS, for example:

```bash
brew install tesseract
brew install tesseract-lang
```

Check that the `eng` and `hin` language data are available with `tesseract --list-langs`.

## Parse question papers

Run the parser on the default input folder (`database/question-paper`):

```bash
python main.py
```

The same command is available as a module:

```bash
python -m src
```

Pass one or more PDF files or directories to select inputs. Directories are searched recursively:

```bash
python main.py database/question-paper/2024-3-A.pdf
python main.py database/question-paper/2023-3-A.pdf database/question-paper/2024-3-A.pdf
python main.py database/question-paper
```

By default, output JSON is written to `parsed/question-paper`. Override the output folder with `-o` or `--output`:

```bash
python main.py -o output/json database/question-paper
```

Input and output paths are resolved from the current working directory. Default folders and the config file are resolved from the project root.

## Configuration

The default paths are set in [`config/paths.json`](../config/paths.json):

```json
{
  "input_folder": "database/question-paper",
  "output_folder": "parsed/question-paper",
  "input_folder_ocr": "database/question-paper-ocr",
  "output_folder_ocr": "parsed/question-paper-ocr"
}
```

Use a different JSON config file with `--config`:

```bash
python main.py --config config/custom-paths.json
```

The config must provide non-empty string values for `input_folder` and `output_folder`. It may also provide `answer_folder` (default: `parsed/answer-key`), `input_folder_ocr` (default: `input_folder`), and `output_folder_ocr` (default: `parsed/ocr`).

See all CLI options with:

```bash
python main.py --help
```

Read and parse warnings are written to stderr. A problem with one PDF does not stop the parser from processing the remaining PDFs; the command returns a non-zero status if any PDF could not be read.

## Extract text from scanned PDFs

Use the OCR package for scanned or image-only question papers. With no input
arguments, it reads PDFs from `input_folder_ocr` and writes text files to
`output_folder_ocr` in `config/paths.json`. It recognizes English and Hindi by
default:

```bash
python -m src.ocr
```

Pass PDF files or folders to override the configured source, or choose another
output folder, OCR language, or render resolution:

```bash
python -m src.ocr scanned-paper.pdf --output output/ocr --language eng+hin --dpi 300
```

OCR results may contain recognition errors. Review the generated text against
the scanned paper before using it as source data.

## Create a combined answer-key PDF

Create one PDF with a page per answer key:

```bash
python main.py --answer-key-pdf
```

The configured `answer_folder` is used as the input folder and, by default, as the output directory for `answer-keys.pdf`. Choose another output path with:

```bash
python main.py --answer-key-pdf --answer-key-pdf-output output/answer-keys.pdf
```

Answers with notes or listed in `review_questions` are highlighted and marked with `?`; note text (or a review flag) appears below the answer grid.

## Create a blank student answer sheet

Create a printable A-D multiple-choice answer sheet:

```bash
python main.py --blank-answer-sheet
```

By default, this writes `blank-answer-sheet.pdf` in the current directory. Set the question count or output path with:

```bash
python main.py --blank-answer-sheet --blank-answer-sheet-questions 100 \
  --blank-answer-sheet-output output/student-answer-sheet.pdf
```

The sheet uses a compact three-column layout. Sheets of up to 150 questions fit on one A4 page; longer sheets are split across pages.

## Question JSON format

Each parsed question-paper JSON file contains exam metadata and a `questions` array:

```json
{
  "source_file": "2024-3-A.pdf",
  "subject_code": "5320",
  "level": "3",
  "set": "A",
  "year": "2024",
  "subject": "FINE ARTS",
  "total_questions": 150,
  "questions": [
    {
      "number": 1,
      "part": "I",
      "subject": "CHILD DEVELOPMENT AND PEDAGOGY",
      "hindi": {
        "question": "Unicode Devanagari question text",
        "options": ["Option 1", "Option 2", "Option 3", "Option 4"],
        "needs_review": false
      },
      "english": {
        "question": "English question text",
        "options": ["Option 1", "Option 2", "Option 3", "Option 4"],
        "needs_review": false
      }
    }
  ]
}
```

Fields that cannot be identified may be `null`; either language object can be `null` if that language was not found. A language object may also contain:

- `passage`: a reading passage associated with the question
- `passage_range`: the inclusive question-number range for the passage
- `needs_review`: a flag for short or formula-like text, or missing/unrecognized options

Treat `needs_review` and parser warnings as prompts to check the original PDF.

## Answer-key data

Answer-key JSON files are reference data under [`parsed/answer-key/`](../parsed/answer-key/), not parser output. Entries use one-based question numbers and option positions. A file can contain multiple accepted options or a `null` option with a note.

Check `answer_source` in each file before using it. The collection includes AI-generated answers that require verification against official keys, along with official-key transcriptions and independent reviews.

## Running tests

The test suite uses Python's built-in `unittest` runner:

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
```

The tests cover configuration and CLI validation, PDF collection and answer-key rendering, booklet splitting, language and option detection, text cleanup, and Kruti Dev conversion.

## Project structure

```text
src/
├── cli.py                      # CLI arguments, config, and batch processing
├── ocr/
│   ├── __init__.py             # Scanned-PDF rendering and Tesseract OCR
│   └── __main__.py             # python -m src.ocr entry point
├── parser/
│   └── booklet.py              # Questions, options, parts, subjects, passages
├── pdf/
│   ├── reader.py               # PDF text extraction and exam metadata
│   ├── answer_key_pdf.py       # Combined answer-key PDF generation
│   └── blank_answer_sheet_pdf.py
└── text/
    ├── cleanup.py              # Cleanup and language detection
    └── kruti.py                # Kruti Dev to Unicode conversion
tests/
└── test_*.py                   # CLI, parser, text, conversion, and PDF tests
```

## Limitations

The standard parser relies on extractable PDF text; use the separate OCR module for scanned or image-heavy PDFs. Encrypted files, unusual fonts, and damaged text extraction may produce incomplete or inaccurate results. Formulae and special glyphs can also be affected. Always compare generated text and JSON with the source paper.
