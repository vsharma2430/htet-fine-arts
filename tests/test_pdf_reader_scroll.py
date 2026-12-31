import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STYLESHEET = (ROOT / "site" / "assets" / "styles.css").read_text(encoding="utf-8")
HTML = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
APP = (ROOT / "site" / "assets" / "app.js").read_text(encoding="utf-8")


def css_rule(selector):
    match = re.search(rf"{re.escape(selector)}\s*\{{([^}}]*)\}}", STYLESHEET, re.DOTALL)
    if not match:
        raise AssertionError(f"Missing CSS rule for {selector}")
    return match.group(1)


class PdfReaderScrollTests(unittest.TestCase):
    def test_study_material_starts_with_file_selection_without_intro_copy(self):
        study_section = HTML[HTML.index('<section id="study-material-section"'):HTML.index(
            '<section id="pdf-reader"'
        )]

        self.assertIn('aria-label="Study material"', study_section)
        self.assertIn('id="study-material-menu"', study_section)
        self.assertNotIn("STUDY LIBRARY", study_section)
        self.assertNotIn(">Study material<", study_section)
        self.assertNotIn("Browse class notes and question banks", study_section)

    def test_study_material_selector_can_collapse_after_selection(self):
        summary = css_rule(".study-material-menu > summary")

        self.assertIn("display: flex", summary)
        self.assertIn("elements.studyMaterialMenu.open = false;", APP)

    def test_mobile_and_tablet_study_material_shows_download_cards_without_reader(self):
        study_material_styles = STYLESHEET[STYLESHEET.index("@media (max-width: 1199.98px)") :]

        self.assertIn('window.matchMedia("(max-width: 1199.98px)")', APP)
        self.assertIn("if (compact) {", APP)
        self.assertIn('download.className = "btn btn-outline-primary study-material-download";', APP)
        self.assertIn("#pdf-reader", study_material_styles)
        self.assertIn("display: none !important", study_material_styles)
        self.assertIn("elements.studyMaterialMenu.open = !isMobile || isCompactStudyMaterial;", APP)

    def test_study_material_cards_have_uniform_grid_dimensions(self):
        library = re.search(r"(?m)^\.study-material-library\s*\{([^}]*)\}", STYLESHEET)
        self.assertIsNotNone(library)
        library = library.group(1)

        self.assertIn("repeat(auto-fit, minmax(min(100%, 15rem), 1fr))", library)
        self.assertIn("grid-auto-rows: 1fr", library)

    def test_compact_material_cards_contain_their_download_button(self):
        compact_start = APP.index("if (compact) {", APP.index("function renderStudyMaterialLibrary"))
        compact_end = APP.index("\n    } else {", compact_start)
        compact_branch = APP[compact_start:compact_end]
        compact_styles = STYLESHEET[STYLESHEET.index("@media (max-width: 1199.98px)") :]

        self.assertIn('cardContent.className = "study-book-card-content";', compact_branch)
        self.assertIn("card.append(download);", compact_branch)
        self.assertIn("border: 1px solid var(--line)", compact_styles)
        self.assertIn("background: var(--surface)", compact_styles)
        self.assertIn("margin-top: auto", compact_styles)

    def test_page_scroll_allows_wheel_events_to_reach_the_page(self):
        page_container = css_rule(".pdf-page-container")

        self.assertIn("overscroll-behavior-y: auto", page_container)
        self.assertIn("max-height: 100dvh", page_container)
        self.assertIn("window.innerHeight - elements.pdfToolbar.getBoundingClientRect().height - 48", APP)

    def test_pdf_scroll_contains_wheel_events_inside_the_reader(self):
        reader_container = css_rule("body.study-material-pdf-scroll .pdf-page-container")

        self.assertIn("overflow: auto", reader_container)
        self.assertIn("overscroll-behavior-y: contain", reader_container)
        self.assertIn("max-height: 100%", reader_container)
        self.assertIn("pdfScrollMode === \"pdf\"", APP)

    def test_book_mode_is_available_on_wide_viewports_and_renders_a_spread(self):
        self.assertIn('id="pdf-book-mode"', HTML)
        self.assertIn('id="pdf-page-canvas-secondary"', HTML)
        self.assertIn("@media (min-width: 768px), (orientation: landscape) and (min-width: 600px)", STYLESHEET)
        self.assertIn("const pages = pdfBookMode ? [pdfPage, pdfPage + 1] : [pdfPage];", APP)

    def test_pdf_controls_follow_the_page_and_share_a_horizontal_toolbar(self):
        reader_start = HTML.index('<section id="pdf-reader"')
        toolbar_start = HTML.index('<div class="pdf-toolbar"', reader_start)
        reader_end = HTML.index("\n        </section>", toolbar_start)
        reader = HTML[reader_start:reader_end]
        toolbar = reader[toolbar_start - reader_start:]
        styles = css_rule(".pdf-toolbar")

        self.assertLess(reader.index('id="pdf-page-container"'), toolbar_start - reader_start)
        self.assertIn('id="pdf-download"', toolbar)
        self.assertNotIn("pdf-reader-heading", reader)
        self.assertNotIn("pdf-document-details", reader)
        self.assertNotIn("pdf-document-title", reader)
        self.assertNotIn("pdf-document-category", reader)
        self.assertIn("position: sticky", styles)
        self.assertIn("bottom: 0", styles)
        self.assertIn("flex-wrap: nowrap", styles)
        self.assertIn("overflow-x: auto", styles)

    def test_pdf_toolbar_buttons_are_icon_only_and_have_tooltips(self):
        toolbar_start = HTML.index('<div class="pdf-toolbar"')
        reader_end = HTML.index("\n        </section>", toolbar_start)
        toolbar = HTML[toolbar_start:reader_end]
        buttons = re.findall(r"<button\b([^>]*)>(.*?)</button>", toolbar, re.DOTALL)
        download = re.search(r'<a\b([^>]*id="pdf-download"[^>]*)>(.*?)</a>', toolbar, re.DOTALL)

        self.assertTrue(buttons)
        self.assertIsNotNone(download)
        for attributes, content in buttons:
            self.assertIn("aria-label=", attributes)
            self.assertIn("title=", attributes)
            self.assertIn('class="pdf-icon"', content)
            self.assertEqual(re.sub(r"<svg\b.*?</svg>", "", content, flags=re.DOTALL).strip(), "")
        self.assertIn("aria-label=", download.group(1))
        self.assertIn("title=", download.group(1))
        self.assertIn('class="pdf-icon"', download.group(2))


if __name__ == "__main__":
    unittest.main()
