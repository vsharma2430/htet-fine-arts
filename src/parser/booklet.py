"""Split extracted booklet text into bilingual question records."""

from __future__ import annotations

from collections import defaultdict
import re

from ..text.cleanup import _tidy, guess_language, join_lines
from ..text.kruti import kruti_to_unicode

_MARKER_RE = re.compile(
    r"^[ \t]*(\d{1,3})\.[ \t]*(?=[ \t]*(?:\r?\n[ \t]*)*\S)", re.M
)
_PART_RE = re.compile(r"PART\s*[\u2013\u2014-]\s*([IVX]+)\b")
_LANG_HEAD_RE = re.compile(
    r"^(?:fgUnh|v\s*a?\s*xz\s*s\s*th).{0,12}(?:HINDI|ENGLISH)\)?\s*$"
)
_HI_DIRECTION_RE = re.compile(r"^\s*funs\s*Z\s*'?\s*k\s*%")
_EN_DIRECTION_RE = re.compile(r"^\s*Direction\s*:")
_PASSAGE_RE = re.compile(
    r"\(\s*Q\.?\s*No\.?\s*(\d+)\s*to\s*(\d+)\s*\)"
    r"|\u00bc\s*i\s*z\s*'\s*u[^\u00bd\d]{0,14}(\d+)\s*[-\u2013]\s*(\d+)\s*\u00bd"
)
_OPT_RE = re.compile(
    r"(?:\(\s*([1-4])\s*\)|(?<!\S)([1-4])\s*\)|\[\s*([1-4])\s*\])"
)

def split_tail(text: str):
    """Cut trailing section headings / directions / passages off a question block.

    Returns (body, passage, header) where
      passage = (lo, hi, text) or None   - a reading passage that follows the block
      header  = (part, subject) or None  - a new PART heading that follows the block
    """
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        norm = _tidy(line)
        if not norm:
            continue
        m = _PART_RE.search(norm)
        if m:
            subject = None
            for nxt in lines[idx + 1 : idx + 3]:
                if "/" in nxt:
                    cand = _tidy(nxt.rsplit("/", 1)[1])
                    if re.fullmatch(r"[A-Z][A-Z .&,()-]+", cand):
                        subject = cand
                        break
            return "\n".join(lines[:idx]), None, (m.group(1), subject)
        if _LANG_HEAD_RE.match(norm):
            return "\n".join(lines[:idx]), None, None
        if _HI_DIRECTION_RE.match(norm) or _EN_DIRECTION_RE.match(norm):
            pm = _PASSAGE_RE.search("\n".join(lines[idx : idx + 3]))
            if pm:
                lo = int(pm.group(1) or pm.group(3))
                hi = int(pm.group(2) or pm.group(4))
                return "\n".join(lines[:idx]), (lo, hi, "\n".join(lines[idx:])), None
            return "\n".join(lines[:idx]), None, None
    return text, None, None


def split_options(body: str):
    """Return (stem, [opt1..opt4]); options may be None if the 4 markers are missing."""
    marks = [
        (m.start(), m.end(), m.group(1) or m.group(2) or m.group(3))
        for m in _OPT_RE.finditer(body)
    ]
    for start in range(len(marks) - 1, -1, -1):
        if marks[start][2] != "1":
            continue
        chain, want = [marks[start]], 2
        for mk in marks[start + 1 :]:
            if mk[2] == str(want):
                chain.append(mk)
                want += 1
                if want == 5:
                    break
        if len(chain) == 4:
            stem = body[: chain[0][0]]
            opts = []
            for k, mk in enumerate(chain):
                end = chain[k + 1][0] if k + 1 < 4 else len(body)
                opts.append(body[mk[1] : end])
            return stem, opts
    return body, None


def build_side(body: str, language: str) -> dict:
    stem_raw, opts_raw = split_options(body)

    def finish(raw: str) -> str:
        text = join_lines(raw.split("\n"))
        return kruti_to_unicode(text) if language == "hindi" else text

    side = {
        "question": finish(stem_raw),
        "options": [_tidy(finish(o)).replace("\n", " ") for o in opts_raw] if opts_raw else [],
    }
    short = [
        ln for ln in body.split("\n")
        if 0 < len(ln.strip()) <= 3 and not ln.strip().startswith("(")
    ]
    side["needs_review"] = bool(
        short or opts_raw is None or re.search(r"[\uf800-\uf8ff\u03b8\u221a]", body)
    )  # formulas (fractions, roots) are not extracted reliably
    side["_raw_options"] = [_tidy(o).replace("\n", " ") for o in opts_raw] if opts_raw else []
    return side


def parse_booklet(stream: str) -> tuple[list[dict], list[str]]:
    warnings: list[str] = []
    markers: list[tuple[int, int, int]] = []
    last, seen = 0, defaultdict(int)
    for m in _MARKER_RE.finditer(stream):
        n = int(m.group(1))
        if n in (last, last + 1) and n >= 1 and seen[n] < 2:
            markers.append((n, m.start(), m.end()))
            seen[n] += 1
            last = n
    if not markers:
        return [], ["no question markers found"]

    part, subject = None, None
    passages: list[tuple[int, int, str]] = []

    def absorb_tail(text: str) -> str:
        nonlocal part, subject
        body, passage, header = split_tail(text)
        if passage:
            passages.append(passage)
        if header:
            part, subject = header[0], header[1] or subject
        return body

    absorb_tail(stream[: markers[0][1]])  # preamble holds the first PART heading

    blocks: dict[int, list[dict]] = defaultdict(list)
    for k, (n, _start, body_start) in enumerate(markers):
        end = markers[k + 1][1] if k + 1 < len(markers) else len(stream)
        cur_part, cur_subject = part, subject  # heading in force for this question
        body = absorb_tail(stream[body_start:end])
        blocks[n].append({"body": body, "part": cur_part, "subject": cur_subject})

    questions: list[dict] = []
    for n in sorted(blocks):
        items = blocks[n]
        langs = [guess_language(it["body"]) for it in items]
        if len(items) == 2:
            if langs == ["english", "hindi"]:
                order = ["english", "hindi"]
            else:  # normal layout: Hindi first, English second
                order = ["hindi", "english"]
        else:
            lang = langs[0]
            if lang == "unknown":
                lang = "english" if re.search(r"[A-Za-z]{4,} [A-Za-z]{3,} [a-z]{3,}", items[0]["body"]) else "hindi"
            order = [lang]
        rec = {
            "number": n,
            "part": items[0]["part"],
            "subject": items[0]["subject"],
            "hindi": None,
            "english": None,
        }
        for lang, it in zip(order, items):
            rec[lang] = build_side(it["body"], lang)
        h, e = rec["hindi"], rec["english"]
        if h and e:  # same raw text in both booklets => language-neutral (numbers, codes)
            for idx, (rh, re_) in enumerate(zip(h["_raw_options"], e["_raw_options"])):
                if rh == re_:
                    h["options"][idx] = re_
        for side in (h, e):
            if side:
                side.pop("_raw_options", None)
        questions.append(rec)

    by_number = {q["number"]: q for q in questions}
    for lo, hi, raw in passages:
        lang = guess_language(raw)
        if lang == "unknown":
            lang = "english"
        lines = [_tidy(ln) for ln in raw.split("\n") if _tidy(ln)]
        text = "\n".join(lines)
        if lang == "hindi":
            text = kruti_to_unicode(text)
        for n in range(lo, hi + 1):
            side = by_number.get(n, {}).get(lang)
            if side is not None:
                side["passage"] = text
                side["passage_range"] = [lo, hi]

    numbers = [q["number"] for q in questions]
    missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
    if missing:
        warnings.append(f"missing question numbers: {missing}")
    for q in questions:
        for lang in ("hindi", "english"):
            side = q[lang]
            if side and len(side["options"]) != 4:
                warnings.append(f"Q{q['number']} ({lang}): found {len(side['options'])} options")
    return questions, warnings
