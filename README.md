# HTET Previous-Year Questions

This repository contains HTET Level 2 and Level 3 question papers, parsed question and answer data, a PDF-to-JSON parser, and revision notes.

## Documentation

- [Developer documentation](src/README.md) - setup, parser usage, CLI options, JSON format, testing, and project structure
- [Revision notes](parsed/revision/README.md) - language-wise English and Hindi study material
- [Practice site](site/) - static GitHub Pages question practice site

## Repository overview

- `database/question-paper/` - source PDFs for Set A, Levels 2 and 3, 2018-2024
- `database/answer-key/` - available official answer-key PDFs
- `parsed/question-paper/` - parsed question-paper JSON
- `parsed/answer-key/` - answer-key reference JSON
- `parsed/revision/` - revision notes by language
- `site/` - responsive practice interface (Bootstrap and Tailwind CSS)
- `.github/workflows/pages.yml` - builds and deploys the practice site to GitHub Pages
- `src/` - parser and OCR implementation
- `tests/` - automated tests

The notes are study aids and are not official HTET material. The parser relies on extractable PDF text and does not perform OCR.

## Practice site

The static site practices Pedagogy questions 1–30 and Fine Arts questions
91–150 in English or Hindi. It matches question papers and answer keys by
identical JSON filename; only pairs
from `parsed/question-paper/` and `parsed/answer-key/` are included in the
published practice data. The Revision section publishes Markdown notes from
`parsed/revision/`; PDFs, OCR text, and unmatched question/key JSON files are
not published. The interface uses Bootstrap components and prefixed Tailwind
utilities together.
Year-wise practice is the default. Mixed / Random shuffles questions across all
paired papers in the selected question group. The Revision navigation displays
the Markdown notes from `parsed/revision/`. Hindi is the default language;
the year-wise view can filter papers by Type 2 (TGT) or Type 3 (PGT) and by
question-paper year (or all years). Language, theme, level, year, paper,
question range, selected study mode, revision note, and practice progress are
saved in the browser's local storage on the device. On phones, the menu and
practice controls close after a selection and only one panel can be open at a
time. The filter bar can reset all saved practice progress without changing
settings or reveal the correct answer for each question while keeping all
answer options visible. The paper-set selector is hidden when the selected
filters leave only one paper.

To preview locally, build and serve the generated directory (do not open
`index.html` directly, since the browser needs to fetch JSON files):

```bash
.venv/bin/python scripts/build_site.py
.venv/bin/python -m http.server --directory dist
```

GitHub Actions deploys the site when changes are pushed to `main`. In the
repository settings, set **Pages → Build and deployment → Source** to **GitHub
Actions**. Some answer keys are AI-generated; verify answers against official
keys.
