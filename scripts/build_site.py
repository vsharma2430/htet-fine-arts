#!/usr/bin/env python3
"""Build a static GitHub Pages site using paired parsed JSON files only."""

import argparse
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
        })

    if output.exists():
        shutil.rmtree(output)
    (output / "assets").mkdir(parents=True)
    for folder in ("question-paper", "answer-key"):
        (output / "parsed" / folder).mkdir(parents=True)
    shutil.copy2(ROOT / "site" / "index.html", output / "index.html")
    shutil.copy2(ROOT / "site" / "assets" / "app.js", output / "assets" / "app.js")
    shutil.copy2(ROOT / "site" / "assets" / "styles.css", output / "assets" / "styles.css")
    for paper in papers:
        shutil.copy2(paper, output / "parsed" / "question-paper" / paper.name)
        shutil.copy2(answer_dir / paper.name, output / "parsed" / "answer-key" / paper.name)
    (output / "manifest.json").write_text(
        json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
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
