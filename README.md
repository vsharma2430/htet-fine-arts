# HTET Previous-Year Questions

This repository brings together HTET Level 2 and Level 3 question papers, parsed question and answer data, a PDF-to-JSON parser, and revision notes in Hindi and English.

The included question-paper collection covers Set A for both levels from 2018 through 2024. The parser extracts bilingual question text from text-based PDFs and writes structured JSON; it does not currently parse answer-key PDFs or combine answers with questions.

## What’s included

- **Question-paper parser:** Batch-process PDFs, extract exam metadata, and organize questions by number, part, and subject.
- **Bilingual extraction:** Store Hindi and English questions and options separately, converting legacy Kruti Dev Hindi text to Unicode Devanagari.
- **Question structure:** Detect four-option choices, reading passages and their question ranges, and repeated part/subject headings.
- **Quality signals:** Report missing question numbers or options and flag question text that may need manual review.
- **PDF utilities:** Generate a combined answer-key PDF and a printable blank A–D answer sheet.
- **Question-paper archive:** Source PDFs and parsed JSON for Set A, Levels 2 and 3, 2018–2024.
- **Answer-key data:** JSON answer sets for the same years and levels, with the source and review information recorded in each file. Official answer-key PDFs are included for 2020 and 2022.
- **Revision notes:** HTET study summaries in English and Hindi, including detailed Hindi chapters for pedagogy, general studies/languages, and fine arts.

## Requirements

- Python 3.10 or newer
- Dependencies listed in [`requirements.txt`](requirements.txt): `pypdf`, `fonttools`, and `reportlab`

## Installation

```bash
git clone <repository-url>
cd pyq
python3 -m venv .venv
```

Activate the virtual environment:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

## Parse question papers

Run the parser on the default input folder (`database/question-paper`):

```bash
python main.py
```

The same command is available as a module:

```bash
python -m src
```

Pass one or more PDF files or directories to select inputs. Directories are searched recursively for PDF files:

```bash
python main.py database/question-paper/2024-3-A.pdf
python main.py database/question-paper/2023-3-A.pdf database/question-paper/2024-3-A.pdf
python main.py database/question-paper
```

By default, output JSON is written to `parsed/question-paper`. Override the output folder with `-o` or `--output`:

```bash
python main.py -o output/json database/question-paper
```

Each output file uses the source PDF’s basename:

```text
database/question-paper/2024-3-A.pdf
  -> parsed/question-paper/2024-3-A.json
```

Input paths and `--output` paths are resolved from the current working directory. Default folders and the config file are resolved from the project root.

### Configuration and help

The default paths are set in [`config/paths.json`](config/paths.json):

```json
{
  "input_folder": "database/question-paper",
  "output_folder": "parsed/question-paper"
}
```

Use a different JSON config file with `--config`:

```bash
python main.py --config config/custom-paths.json
```

The config file must provide non-empty string values for `input_folder` and `output_folder`. It may also provide `answer_folder` (default: `parsed/answer-key`) for the answer-key PDF mode. See all CLI options with:

```bash
python main.py --help
```

Read and parse warnings are written to stderr. A problem with one PDF does not prevent the parser from continuing with the others; the command returns a non-zero status if any PDF could not be read.

### Create a combined answer-key PDF

Create one concise PDF with a page per answer key. Answers with a non-empty `note` are highlighted and marked with `?`; the note text is included below the answer grid.

```bash
python main.py --answer-key-pdf
```

The configured `answer_folder` in `config/paths.json` is used as the input folder and, by default, as the PDF output folder (`answer-keys.pdf`). Choose a different output path with:

```bash
python main.py --answer-key-pdf --answer-key-pdf-output output/answer-keys.pdf
```

### Create a blank student answer sheet

Create a printable A–D multiple-choice answer sheet for 150 questions:

```bash
python main.py --blank-answer-sheet
```

By default, this writes `blank-answer-sheet.pdf` in the current directory. Set a different question count or output path with:

```bash
python main.py --blank-answer-sheet --blank-answer-sheet-questions 100 \
  --blank-answer-sheet-output output/student-answer-sheet.pdf
```

The sheet uses a compact three-column layout, so all 150 questions fit on one A4 page.
Longer sheets are split across pages.

## Question JSON format

Each parsed question-paper JSON file contains exam metadata and a `questions` array. The parser identifies metadata from the paper and, when needed, the filename.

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

Fields that cannot be identified may be `null`; either language object can also be `null` if that language was not found. A language object may additionally include:

- `passage`: a reading passage associated with the question
- `passage_range`: the inclusive question-number range for that passage, such as `[20, 24]`
- `needs_review`: a flag for short or formula-like extracted text, or missing/unrecognized options

Treat `needs_review` and parser warnings as prompts to check the original PDF; they do not guarantee that all extraction errors have been detected.

## Running tests

The test suite uses Python's built-in `unittest` runner and requires no external test framework. Install the project dependencies first, then run:

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
```

The tests cover configuration and CLI validation, PDF collection and answer-key rendering, booklet splitting, language/option detection, text cleanup, and Kruti Dev conversion.

## Answer-key data

The repository includes one answer-key JSON file for each included year and level under `parsed/answer-key/`. These are **reference data**, not output produced by the question-paper CLI. Answer entries use one-based question numbers and one-based option positions. An entry can also contain multiple accepted option positions, or a `null` option with a note when no option is specified.

Check `answer_source` in each file before using it. The collection includes AI-generated answers that must be verified against an official key, as well as official-key transcriptions for 2020 (draft) and 2022 (final). Official-key files also include an independent AI review and comparisons; AI-generated files may list questions for review. These datasets are not merged into the question-paper JSON.

## Revision notes

The notes are study aids based on previous papers, not official HTET material or a substitute for the current syllabus and textbooks. Review facts against trusted sources, especially where a note marks uncertainty.

- [English revision summaries](parsed/revision/english/README.md): General Studies and Languages, Child Development and Pedagogy, and Fine Arts.
- [Hindi revision summaries and detailed chapters](parsed/revision/hindi/README.md): the same subject areas, with chapter-by-chapter material.

## Repository layout

```text
.
├── config/
│   └── paths.json                  # Default parser input/output folders
├── database/
│   ├── question-paper/             # Source question-paper PDFs (2018–2024)
│   └── answer-key/                 # Available official answer-key PDFs
├── parsed/
│   ├── question-paper/             # Parsed question-paper JSON
│   ├── answer-key/                 # Answer-key reference JSON
│   └── revision/
│       ├── english/                # English revision summaries
│       └── hindi/                  # Hindi summaries and detailed chapters
├── src/
│   ├── cli.py                      # CLI arguments, config, and batch processing
│   ├── pdf/
│   │   ├── reader.py               # PDF text extraction and exam metadata
│   │   ├── answer_key_pdf.py       # Combined answer-key PDF generation
│   │   └── blank_answer_sheet_pdf.py # Printable blank answer-sheet generation
│   ├── parser/booklet.py           # Questions, options, parts, subjects, passages
│   └── text/
│       ├── cleanup.py              # Extracted-text cleanup and language detection
│       └── kruti.py                # Kruti Dev to Unicode conversion
├── tests/
│   └── test_*.py                   # CLI, parser, text, conversion, and PDF tests
├── main.py                         # Script entry point
├── requirements.txt
└── README.md
```

## Limitations

The parser relies on extractable PDF text; it does not perform OCR. Scanned or image-heavy PDFs, encrypted files, unusual fonts, or damaged text extraction may produce incomplete or inaccurate results. Formulae and special glyphs can also be affected during extraction. Always compare generated JSON with the source paper before relying on it.
