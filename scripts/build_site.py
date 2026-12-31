#!/usr/bin/env python3
"""Build a static GitHub Pages site from paired question data and revision notes."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def build(output: Path) -> int:
    output = output.resolve()
    if output == ROOT or ROOT not in output.parents:
        raise ValueError("Output directory must be inside the repository and not its root")

    question_dir = ROOT / "parsed" / "question-paper"
    answer_dir = ROOT / "parsed" / "answer-key"
    revision_dir = ROOT / "parsed" / "revision"
    study_material_dir = ROOT / "study-material"
    papers = sorted(
        path for path in question_dir.glob("*.json")
        if (answer_dir / path.name).is_file()
    )
    if not papers:
        raise ValueError("No matching question-paper and answer-key JSON pairs found")

    entries = []
    for paper in papers:
        key = answer_dir / paper.name
        question_data = json.loads(paper.read_text(encoding="utf-8"))
        answer_data = json.loads(key.read_text(encoding="utf-8"))
        if not isinstance(question_data.get("questions"), list):
            raise ValueError(f"{paper} must contain a questions array")
        if not isinstance(answer_data.get("answers"), list):
            raise ValueError(f"{key} must contain an answers array")

        entries.append({
            "id": paper.stem,
            "questionPaper": f"parsed/question-paper/{paper.name}",
            "answerKey": f"parsed/answer-key/{key.name}",
            "questionNumbers": sorted(
                question["number"] for question in question_data["questions"]
                if isinstance(question.get("number"), int)
            ),
        })

    revision_files = sorted(revision_dir.rglob("*.md"))
    revision_entries = []
    category_names = {
        "fine-arts": "Fine Arts",
        "gk": "General Studies",
        "pedagogy": "Pedagogy",
    }
    for note in revision_files:
        relative = note.relative_to(revision_dir)
        parts = relative.parts
        language = parts[0] if parts[0] in ("english", "hindi") else "all"
        category_slug = (
            Path(parts[1]).stem if len(parts) == 2 and parts[1].lower() != "readme.md"
            else parts[1] if len(parts) > 2
            else "overview"
        )
        category = category_names.get(category_slug, "Overview")
        title = next(
            (line[2:].strip() for line in note.read_text(encoding="utf-8").splitlines()
             if line.startswith("# ")),
            note.stem.replace("-", " ").title(),
        )
        revision_entries.append({
            "path": f"parsed/revision/{relative.as_posix()}",
            "language": language,
            "category": category,
            "title": title,
        })

    study_manifest = json.loads(
        (ROOT / "site" / "study-material.json").read_text(encoding="utf-8")
    )
    study_entries = []
    for entry in study_manifest:
        filename = entry.get("file")
        if (
            not isinstance(filename, str)
            or Path(filename).name != filename
            or not filename.lower().endswith(".pdf")
        ):
            raise ValueError(f"Invalid study-material filename: {filename!r}")
        source = study_material_dir / filename
        if not source.is_file():
            raise ValueError(f"Study-material PDF does not exist: {source}")
        if not all(isinstance(entry.get(key), str) and entry[key] for key in ("title", "category", "description")):
            raise ValueError(f"Study-material entry must include title, category, and description: {filename}")
        study_entries.append({
            "file": filename,
            "path": f"study-material/{filename}",
            "title": entry["title"],
            "category": entry["category"],
            "description": entry["description"],
        })

    if output.exists():
        shutil.rmtree(output)
    (output / "assets").mkdir(parents=True)
    (output / "study-material").mkdir(parents=True)
    for folder in ("question-paper", "answer-key"):
        (output / "parsed" / folder).mkdir(parents=True)
    (output / "parsed" / "revision").mkdir(parents=True)
    app_script = ROOT / "site" / "assets" / "app.js"
    styles = ROOT / "site" / "assets" / "styles.css"
    app_icon = ROOT / "site" / "assets" / "app.svg"
    asset_version = hashlib.sha256(
        app_script.read_bytes()
        + b"\0"
        + styles.read_bytes()
        + b"\0"
        + app_icon.read_bytes()
    ).hexdigest()[:12]
    index_html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    index_html = index_html.replace('src="assets/app.js"', f'src="assets/app.js?v={asset_version}"')
    index_html = index_html.replace('href="assets/styles.css"', f'href="assets/styles.css?v={asset_version}"')
    index_html = index_html.replace('href="assets/app.svg"', f'href="assets/app.svg?v={asset_version}"')
    index_html = index_html.replace('src="assets/app.svg"', f'src="assets/app.svg?v={asset_version}"')
    (output / "index.html").write_text(index_html, encoding="utf-8")
    shutil.copy2(app_script, output / "assets" / "app.js")
    shutil.copy2(styles, output / "assets" / "styles.css")
    shutil.copy2(app_icon, output / "assets" / "app.svg")
    for paper in papers:
        shutil.copy2(paper, output / "parsed" / "question-paper" / paper.name)
        shutil.copy2(answer_dir / paper.name, output / "parsed" / "answer-key" / paper.name)
    for note in revision_files:
        destination = output / "parsed" / "revision" / note.relative_to(revision_dir)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(note, destination)
    for entry in study_entries:
        shutil.copy2(
            study_material_dir / entry["file"],
            output / entry["path"],
        )
    (output / "manifest.json").write_text(
        json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / "revision-manifest.json").write_text(
        json.dumps(revision_entries, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / "study-material.json").write_text(
        json.dumps(study_entries, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / ".nojekyll").touch()
    return len(entries)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    print(f"Built {build(args.output)} paired papers into {args.output}")


if __name__ == "__main__":
    main()
