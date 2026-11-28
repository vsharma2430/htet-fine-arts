# PYQ

PYQ converts bilingual Haryana Teacher Eligibility Test (HTET) question-paper PDFs into structured JSON.

The parser reads extracted PDF text, separates each question into Hindi and English records, detects the part and subject, and converts legacy Kruti Dev Hindi text to Unicode Devanagari. The repository includes sample PDFs and previously generated JSON output for 2018-2024.

## Features

- Batch-processes PDF folders or individual PDFs
- Extracts exam metadata such as year, level, set, subject, and subject code
- Produces separate Hindi and English question and option fields
- Detects exam parts and subjects
- Associates reading passages with their question ranges
- Flags questions with missing options, missing sequence numbers, or text that may need manual review
- Removes repeated overstrike text and PDF page markers
- Supports legacy Kruti Dev text encoded in PDFs

## Requirements

- Python 3.10 or newer
- `pypdf`
- `fonttools`

## Installation

Clone the repository, enter it, and install the dependencies:

```bash
git clone <repository-url>
cd pyq
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

On Windows, activate the virtual environment with:

```powershell
.venv\Scripts\activate
```

## Usage

Process every PDF under the default input folder:

```bash
python3 main.py
```

You can also use the package entry point:

```bash
python3 -m src
```

The default input and output folders are configured in `config/paths.json`:

```json
{
  "input_folder": "database/question-paper",
  "output_folder": "parsed/question-paper"
}
```

### Process specific PDFs or folders

Passing one or more paths overrides `input_folder`:

```bash
python3 main.py database/question-paper/2024-3-A.pdf
python3 main.py database/question-paper/2023-3-A.pdf database/question-paper/2024-3-A.pdf
python3 main.py database/question-paper
```

Folders are scanned recursively for `.pdf` files.

### Choose an output folder

Use `-o` or `--output` to override `output_folder`:

```bash
python3 main.py -o output/json database/question-paper
```

Each PDF is written to a JSON file with the same base name, for example:

```text
database/question-paper/2024-3-A.pdf
  -> output/json/2024-3-A.json
```

### Use another config file

```bash
python3 main.py --config config/custom-paths.json
```

Relative config paths and folder values are resolved from the repository root.

### CLI help

```bash
python3 main.py --help
```

## JSON output

The generated JSON contains exam metadata followed by a `questions` array:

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

Either language field can be `null` when the parser cannot identify that language. A language side may also include:

- `passage`: text from a reading comprehension passage
- `passage_range`: the inclusive question-number range, such as `[20, 24]`
- `needs_review`: `true` when the parser detects short text, formula-like glyphs, or fewer/missing options

Answer keys are stored separately under `parsed/answer-key/` using the same basename as the question paper. Each JSON file contains exam metadata and an `answers` array with one-based question numbers and one-based option positions. Multiple accepted options are represented as an array; `null` with a note represents an official key that awards credit without specifying an option. The `answer_source` field distinguishes official answer-key PDFs from AI-generated keys, which also include a `review_questions` list for low-confidence answers. Keys transcribed from official PDFs also include an `ai_review` object with independent AI answers and comparisons to the official key; `uncertain_questions` lists low-confidence question numbers. Verify AI-generated answers against an official key before relying on them.

Warnings are printed to stderr and do not stop the remaining PDFs from being processed.

## Repository layout

```text
.
├── config/
│   └── paths.json             # Default input and output directories
├── database/
│   ├── question-paper/        # Source HTET question-paper PDFs
│   └── answer-key/            # Answer-key PDFs (not currently imported)
├── parsed/
│   ├── question-paper/        # Generated question-paper JSON files
│   └── answer-key/            # Answer-key JSON files matched by filename
├── src/
│   ├── cli.py                 # Argument parsing and batch processing
│   ├── pdf/reader.py          # PDF text extraction and metadata parsing
│   ├── parser/booklet.py      # Question, option, part, subject, and passage parsing
│   └── text/
│       ├── cleanup.py         # Page-marker removal and language detection
│       └── kruti.py           # Kruti Dev to Unicode conversion
├── main.py                    # Compatibility entry point
└── requirements.txt
```

## Data quality and limitations

This is a text-based parser for PDFs with extractable text. Scanned PDFs, encrypted PDFs, unusual fonts, and heavily image-based pages may not parse reliably.

PDF extraction can produce formula or special-character artifacts. Use `needs_review` and the CLI warnings as a signal to verify the generated JSON against the original PDF rather than as proof of perfect extraction.

The answer-key PDFs under `database/answer-key/` are stored as reference files; the current CLI does not parse or merge answers into the JSON output.