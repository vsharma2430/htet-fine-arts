# HTET Previous-Year Questions

This repository contains HTET Level 2 and Level 3 question papers, parsed question and answer data, a PDF-to-JSON parser, and revision notes.

## Documentation

- [Developer documentation](src/README.md) - setup, parser usage, CLI options, JSON format, testing, and project structure
- [Revision notes](parsed/revision/README.md) - language-wise English and Hindi study material

## Repository overview

- `database/question-paper/` - source PDFs for Set A, Levels 2 and 3, 2018-2024
- `database/answer-key/` - available official answer-key PDFs
- `parsed/question-paper/` - parsed question-paper JSON
- `parsed/answer-key/` - answer-key reference JSON
- `parsed/revision/` - revision notes by language
- `src/` - parser and OCR implementation
- `tests/` - automated tests

The notes are study aids and are not official HTET material. The parser relies on extractable PDF text and does not perform OCR.
