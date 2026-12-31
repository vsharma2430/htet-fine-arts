import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_site import ROOT, build


class BuildSiteTests(unittest.TestCase):
    def test_build_publishes_paired_data_and_study_library(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp_dir:
            output = Path(temp_dir) / "site"
            count = build(output)

            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            expected = {
                path.stem
                for path in (ROOT / "parsed" / "question-paper").glob("*.json")
                if (ROOT / "parsed" / "answer-key" / path.name).is_file()
            }
            revision_files = list((ROOT / "parsed" / "revision").rglob("*.md"))
            revision_manifest = json.loads((output / "revision-manifest.json").read_text(encoding="utf-8"))
            app_script = (ROOT / "site" / "assets" / "app.js").read_bytes()
            styles = (ROOT / "site" / "assets" / "styles.css").read_bytes()
            app_icon = (ROOT / "site" / "assets" / "app.svg").read_bytes()
            asset_version = hashlib.sha256(
                app_script + b"\0" + styles + b"\0" + app_icon
            ).hexdigest()[:12]
            built_html = (output / "index.html").read_text(encoding="utf-8")
            study_manifest = json.loads(
                (output / "study-material.json").read_text(encoding="utf-8")
            )
            self.assertEqual(count, len(expected))
            self.assertEqual(len(manifest), count)
            self.assertEqual({entry["id"] for entry in manifest}, expected)
            self.assertIn(f'assets/app.js?v={asset_version}', built_html)
            self.assertIn(f'assets/styles.css?v={asset_version}', built_html)
            self.assertEqual(len(revision_manifest), len(revision_files))
            self.assertTrue(all(entry["path"].endswith(".md") for entry in revision_manifest))
            self.assertEqual(
                len(list((output / "parsed" / "revision").rglob("*.md"))),
                len(revision_files),
            )
            self.assertTrue(all(entry["id"] == Path(entry["questionPaper"]).stem for entry in manifest))
            self.assertTrue(all(entry["id"] == Path(entry["answerKey"]).stem for entry in manifest))
            self.assertEqual(
                len(list((output / "parsed" / "question-paper").glob("*.json"))),
                count,
            )
            self.assertEqual(
                len(list((output / "parsed" / "answer-key").glob("*.json"))),
                count,
            )
            self.assertFalse((output / "parsed" / "answer-key" / "format.json").exists())
            self.assertFalse((output / "parsed" / "answer-key" / "2016-3-A.json").exists())
            self.assertFalse(list((output / "parsed" / "revision").rglob("*.pdf")))
            self.assertEqual(len(study_manifest), 7)
            self.assertTrue(all(
                (output / entry["path"]).is_file()
                and (output / entry["path"]).stat().st_size > 0
                for entry in study_manifest
            ))
            self.assertTrue((output / ".nojekyll").is_file())

    def test_build_rejects_output_outside_repository(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            outside = Path(temporary_directory) / "site"

            with self.assertRaisesRegex(ValueError, "inside the repository"):
                build(outside)


if __name__ == "__main__":
    unittest.main()
