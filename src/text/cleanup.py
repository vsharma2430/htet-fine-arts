"""Clean extracted text and infer its language."""

from __future__ import annotations

import re

# --------------------------------------------------------------------------- #
# Text clean-up helpers
# --------------------------------------------------------------------------- #

# bold words are overstruck 3-4 times by the PDF producer: "lR; lR; lR; lR;"
_OVERSTRIKE_RE = re.compile(r"(?<!\S)(\S{2,}?)(?:[ \t]*\1){2,3}(?!\S)")
_PAGE_MARK_RE = re.compile(
    r"^\s*(?:\[\s*\d+\s*/\s*[A-Z]\s*\]|\[\s*\d+\s*\]\s*\[\s*[A-Z]\s*\]|"
    r"\[\s*[A-Z]\s*\]\s*\[\s*\d+\s*\])\s*$"
)
_PAGE_LEVEL_RE = re.compile(r"^\s*\[\s*Level[^\]]*\]\s*(?:P\.\s*T\.\s*O\.)?\s*$")
_PAGE_HEAD_RE = re.compile(
    r"(?:\[\s*\d+\s*/\s*[A-Z]\s*\]|\[\s*\d+\s*\]\s*\[\s*[A-Z]\s*\]|"
    r"\[\s*[A-Z]\s*\]\s*\[\s*\d+\s*\])"
)

_ENGLISH_WORDS = {
    "the", "of", "is", "which", "following", "what", "are", "was", "and", "for", "with",
    "from", "this", "that", "who", "not", "has", "have", "its", "their", "how", "between",
    "then", "when", "will", "can", "these", "been", "only", "both", "all", "any",
    "correct", "match", "list", "choose", "option", "you", "your", "she", "he", "his", "her",
}
_KRUTI_WORDS = {
    "ds", "dk", "dh", "esa", "ls", "gS", "gSa", "ij", "dks", "ugha", "Hkh", "vkSj", "dkSu",
    "gksrk", "gksrh", "gksrs", "ftl", "fuEufyf[kr", "gS]", "dh;k", "Fkk", "Fks", "us", "ls]",
}


_OVERSTRIKE_MULTI_RE = re.compile(r"(?<!\S)((?:\S+[ \t]+){1,5}\S+)(?:[ \t]+\1){2,3}(?!\S)")
_OVERSTRIKE_PUNCT_RE = re.compile(r"([%\u00bc\u00bd])(?:[ \t]*\1)+")


def collapse_overstrike(text: str) -> str:
    text = _OVERSTRIKE_MULTI_RE.sub(r"\1", text)
    text = _OVERSTRIKE_RE.sub(r"\1", text)
    return _OVERSTRIKE_PUNCT_RE.sub(r"\1", text)


def guess_language(text: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9'\"&;\[\]/?]+", text)
    english = sum(1 for t in tokens if t.lower().strip("'\".,;:?()") in _ENGLISH_WORDS)
    hindi = sum(1 for t in tokens if t in _KRUTI_WORDS)
    if english > hindi:
        return "english"
    if hindi > english:
        return "hindi"
    return "unknown"


def _tidy(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text).strip()
    return re.sub(r"\(\s+|\s+\)", lambda m: "(" if "(" in m.group(0) else ")", text)


_LIST_ITEM_RE = re.compile(
    r"^(?:\(\s*(?:[a-dA-D]|i{1,3}|iv)\s*\)|Choose\b|Assertion\b|Reason\b|lgh\s*dwV|vfHkdFku|dkj\.k\s*\()"
)


def join_lines(lines: list[str]) -> str:
    """Re-flow wrapped lines, but keep (a)/(b)/(i)... list items on their own line."""
    parts: list[str] = []
    for line in lines:
        line = _tidy(line)
        if not line:
            continue
        if not parts or _LIST_ITEM_RE.match(line):
            parts.append(line)
        else:
            parts[-1] += " " + line
    return "\n".join(parts)
