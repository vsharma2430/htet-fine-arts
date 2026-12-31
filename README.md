# HTET Fine Arts Previous-Year Questions

[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Live%20site-blue)](https://vsharma2430.github.io/htet-fine-arts/)

A collection and practice toolkit for HTET Fine Arts and Pedagogy previous-year questions. The repository includes source PDFs, parsed bilingual question data, answer keys, revision notes, a PDF parser, and a static browser-based practice site.

**[Revision notes](parsed/revision/README.md)**

## Practice site

**[Open the practice site](https://vsharma2430.github.io/htet-fine-arts/)**

- Practice Fine Arts questions (91-150) or Pedagogy questions (1-30).
- Switch between English and Hindi.
- Filter by Type 2 (TGT), Type 3 (PGT), set, and year.
- Practice in year-wise or mixed/random mode.
- Read the included revision notes.
- Browse the study-material library and read its PDFs in the built-in PDF.js reader.
- Save language, theme, filters, revision position, and practice progress in browser local storage.
- Reveal answers while keeping all options visible.
- Use the responsive interface on desktop, tablet, or mobile.

The published site contains matching question-paper and answer-key JSON pairs, revision notes, and the PDFs listed in `site/study-material.json`. PDFs are copied into the deployment at build time and rendered in the browser with PDF.js from jsDelivr.

## Repository contents

| Path | Description |
| --- | --- |
| `database/question-paper/` | Source HTET Level 2 and Level 3 PDF question papers |
| `database/question-paper-ocr/` | Scanned PDF inputs for OCR |
| `database/answer-key/` | Available official answer-key PDFs |
| `parsed/question-paper/` | Parsed bilingual question JSON |
| `parsed/question-paper-ocr/` | OCR text produced from scanned papers |
| `parsed/answer-key/` | Answer-key JSON files |
| `parsed/revision/` | English and Hindi revision notes |
| `study-material/` | PDFs published in the study library |
| `site/` | Static practice-site HTML, CSS, and JavaScript |
| `site/study-material.json` | Study-library titles and PDF catalog |
| `scripts/build_site.py` | Builds the deployable GitHub Pages directory |
| `src/` | PDF parser, OCR, CLI, and PDF-generation utilities |
| `tests/` | Automated Python tests |
| `.github/workflows/pages.yml` | GitHub Pages build and deployment workflow |

## Local preview

Python 3.10 or newer is required. Create the repository-local virtual environment and install the dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

Build the practice site and serve it locally:

```bash
.venv/bin/python scripts/build_site.py
.venv/bin/python -m http.server --directory dist
```

Then visit `http://localhost:8000`. Do not open `dist/index.html` directly: the application loads JSON data from the server.

To build into a custom location inside the repository:

```bash
.venv/bin/python scripts/build_site.py --output dist
```

## Parsing question papers

Run the parser against the default question-paper directory:

```bash
.venv/bin/python main.py
```

Or process selected files:

```bash
.venv/bin/python main.py database/question-paper/2024-3-A.pdf
.venv/bin/python main.py database/question-paper/2023-3-A.pdf database/question-paper/2024-3-A.pdf
```

The generated JSON is written to `parsed/question-paper/` by default. For OCR, PDF-generation commands, CLI options, JSON formats, and full configuration details, see [Developer documentation](src/README.md).

### OCR requirement

OCR support needs the native Tesseract executable in addition to the Python dependencies:

```bash
# macOS
brew install tesseract tesseract-lang

# Verify English and Hindi language data
tesseract --list-langs
```

## Running tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## Deployment

The repository automatically builds and deploys the practice site to GitHub Pages whenever changes are pushed to `main`, or when the workflow is started manually.

In the repository settings, configure **Pages > Build and deployment > Source** as **GitHub Actions**.

## Data and answer accuracy

- Revision notes are study aids, not official HTET material.
- Parsed questions must be checked against the original PDFs.
- Some answer-key files are transcriptions or AI-generated references. Verify answers against official keys before relying on them.
- Each answer-key JSON should be reviewed for an `answer_source` that identifies its origin or review status.
- OCR output can contain recognition errors and is not published in the practice site.

## Contributing

Contributions are welcome. Useful contributions include:

- Adding official or independently verified answer-key data.
- Correcting parsed questions or bilingual text.
- Adding review notes for ambiguous questions.
- Improving revision material.
- Adding or updating automated tests.

Before submitting a change, run the test suite and build the practice site:

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/build_site.py --output dist
```
