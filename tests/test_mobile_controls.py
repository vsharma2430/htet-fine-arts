import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STYLESHEET = (ROOT / "site" / "assets" / "styles.css").read_text(encoding="utf-8")
HTML = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
APP = (ROOT / "site" / "assets" / "app.js").read_text(encoding="utf-8")


class MobileControlTests(unittest.TestCase):
    def test_mobile_settings_and_details_controls_have_task_specific_labels_and_positions(self):
        mobile_styles = STYLESHEET[STYLESHEET.index("@media (max-width: 767.98px)") :]
        topbar = re.search(r"\.topbar-disclosure\s*\{([^}]*)\}", mobile_styles).group(1)
        details = re.search(r"\.mobile-control-drawer\s*\{([^}]*)\}", mobile_styles).group(1)
        settings_summary = re.search(
            r'<summary aria-label="Settings" title="Settings">(.*?)</summary>',
            HTML,
            re.DOTALL,
        ).group(1)
        details_summary = re.search(
            r'<summary aria-label="Details" title="Details">(.*?)</summary>',
            HTML,
            re.DOTALL,
        ).group(1)

        self.assertIn("grid-column: 3", topbar)
        self.assertIn("grid-column: 2", details)
        self.assertIn('<circle cx="12" cy="12" r="3">', settings_summary)
        self.assertIn('<circle cx="12" cy="12" r="9">', details_summary)

    def test_details_control_is_disabled_in_study_material_mode(self):
        self.assertIn('const disabled = mode === "study-material";', APP)
        self.assertIn('setAttribute("aria-disabled", String(disabled))', APP)
        self.assertIn("tabIndex = disabled ? -1 : 0", APP)
        self.assertIn('if (mode === "study-material") event.preventDefault();', APP)
        self.assertIn('.mobile-control-drawer > summary[aria-disabled="true"]', STYLESHEET)


if __name__ == "__main__":
    unittest.main()
