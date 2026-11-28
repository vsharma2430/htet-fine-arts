import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_site import ROOT, build


class BuildSiteTests(unittest.TestCase):
    def test_build_publishes_only_paired_json_and_creates_manifest(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp_dir:
            output = Path(temp_dir) / "site"
            count = build(output)

            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            expected = {
                path.stem
                for path in (ROOT / "parsed" / "question-paper").glob("*.json")
                if (ROOT / "parsed" / "answer-key" / path.name).is_file()
            }
            self.assertEqual(count, len(expected))
            self.assertEqual(len(manifest), count)
            self.assertEqual({entry["id"] for entry in manifest}, expected)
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
            self.assertTrue((output / ".nojekyll").is_file())


if __name__ == "__main__":
    unittest.main()
