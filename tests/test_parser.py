import unittest

from src.parser.booklet import (
    parse_booklet,
    split_options,
    split_tail,
)
from src.text.cleanup import collapse_overstrike, guess_language, join_lines
from src.text.kruti import kruti_to_unicode


class BookletParserTests(unittest.TestCase):
    def test_split_options_returns_four_options_and_separate_stem(self):
        stem, options = split_options(
            "What is the answer?\n(1) Alpha\n(2) Beta\n(3) Gamma\n(4) Delta"
        )

        self.assertEqual(stem, "What is the answer?\n")
        self.assertEqual(len(options), 4)
        self.assertIn("Alpha", options[0])
        self.assertIn("Delta", options[3])

    def test_split_options_reports_missing_option_chain(self):
        stem, options = split_options("No options here")

        self.assertEqual(stem, "No options here")
        self.assertIsNone(options)

    def test_split_tail_detects_part_heading_after_question(self):
        body, passage, header = split_tail(
            "Question text\nPART - II\nCHILD DEVELOPMENT / PEDAGOGY"
        )

        self.assertEqual(body, "Question text")
        self.assertIsNone(passage)
        self.assertEqual(header[0], "II")
        self.assertIn("PEDAGOGY", header[1])

    def test_parse_booklet_returns_sequential_bilingual_questions(self):
        stream = (
            "1. What is the following answer?\n"
            "(1) One\n(2) Two\n(3) Three\n(4) Four\n"
            "2. Which option is correct?\n"
            "(1) Red\n(2) Blue\n(3) Green\n(4) Yellow\n"
        )

        questions, warnings = parse_booklet(stream)

        self.assertEqual([question["number"] for question in questions], [1, 2])
        self.assertIsNone(questions[0]["hindi"])
        self.assertEqual(
            questions[0]["english"]["options"],
            ["One", "Two", "Three", "Four"],
        )
        self.assertFalse(questions[0]["english"]["needs_review"])
        self.assertEqual(warnings, [])

    def test_parse_booklet_warns_about_missing_numbers_and_options(self):
        stream = (
            "1. Complete the sentence.\n"
            "(1) A\n(2) B\n"
            "3. Choose the answer.\n"
            "(1) C\n(2) D\n(3) E\n"
        )

        questions, warnings = parse_booklet(stream)

        self.assertEqual([question["number"] for question in questions], [1, 3])
        self.assertTrue(any("missing question numbers: [2]" in warning for warning in warnings))
        self.assertTrue(any("(english)" in warning for warning in warnings))

    def test_split_options_supports_square_and_bare_option_labels(self):
        stem, options = split_options(
            "Choose the code.\n[1] Alpha\n[2] Beta\n[3] Gamma\n[4] Delta"
        )

        self.assertIn("Choose the code", stem)
        self.assertEqual(len(options), 4)

        stem, options = split_options(
            "Choose the code.\n1) Alpha\n2) Beta\n3) Gamma\n4) Delta"
        )

        self.assertIn("Choose the code", stem)
        self.assertEqual(len(options), 4)

    def test_split_options_uses_the_last_complete_option_chain(self):
        text = (
            "The repeated text includes 1) stray\n"
            "(1) Alpha\n(2) Beta\n(3) Gamma\n(4) Delta"
        )

        stem, options = split_options(text)

        self.assertIn("repeated text", stem)
        self.assertEqual(len(options), 4)
        self.assertIn("Delta", options[3])

    def test_parse_booklet_returns_empty_result_when_markers_are_missing(self):
        questions, warnings = parse_booklet("No numbered questions in this stream")

        self.assertEqual(questions, [])
        self.assertEqual(warnings, ["no question markers found"])

    def test_split_tail_extracts_reading_passage(self):
        body, passage, header = split_tail(
            "Question text\nDirection : (Q. No. 5 to 7)\nThe passage is here."
        )

        self.assertEqual(body, "Question text")
        self.assertEqual(passage[0:2], (5, 7))
        self.assertIn("The passage is here.", passage[2])
        self.assertIsNone(header)


class TextCleanupTests(unittest.TestCase):
    def test_collapse_overstrike_repeated_word_and_symbol(self):
        self.assertEqual(collapse_overstrike("true true true"), "true")
        self.assertEqual(collapse_overstrike("\u00bc \u00bc"), "\u00bc")

    def test_guess_language_uses_known_words(self):
        self.assertEqual(guess_language("What is the following answer"), "english")
        self.assertEqual(guess_language("dkSu lkS gS"), "hindi")
        self.assertEqual(guess_language("12345"), "unknown")

    def test_join_lines_preserves_list_items(self):
        text = join_lines(
            ["A wrapped question", "continues here", "(a) First", "(b) Second"]
        )

        self.assertEqual(
            text,
            "A wrapped question continues here\n(a) First\n(b) Second",
        )


class KrutiConversionTests(unittest.TestCase):
    def test_converts_independent_vowel_and_consonant(self):
        self.assertEqual(kruti_to_unicode("v"), "अ")
        self.assertEqual(kruti_to_unicode("dk"), "का")

    def test_preserves_option_labels_and_quoted_latin_text(self):
        result = kruti_to_unicode('(a) "sun shines brightly"')

        self.assertIn("(a)", result)
        self.assertIn('"sun shines brightly"', result)

    def test_preserves_real_question_mark_and_percent(self):
        self.assertEqual(kruti_to_unicode("iz'u ?"), "प्रश्न ?")
        self.assertIn("%", kruti_to_unicode("50%"))


if __name__ == "__main__":
    unittest.main()
