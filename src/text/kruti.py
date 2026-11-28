"""Convert legacy Kruti Dev text to Unicode Devanagari."""

from __future__ import annotations

import re

REPH = "\ue000"  # placeholder for the "Z" (reph) glyph, repositioned afterwards

KRUTI_MAP: dict[str, str] = {
    # independent vowels
    "vks": "ओ", "vkS": "औ", "vk": "आ", "v\u201a": "ऑ", "v": "अ",
    "bZ": "ई", "b": "इ", "m": "उ", "Å": "ऊ", ",s": "ऐ", "_": "ऋ",
    # vowel signs
    "ks": "ो", "kS": "ौ", "k": "ा", "f": "ि", "h": "ी", "q": "ु", "w": "ू",
    "s": "े", "S": "ै", "a": "ं", "¡": "ँ", "W": "ॉ", "~": "्",
    "z": "्र", "ª": "्र", "Z": REPH,
    # full consonants (some are "half form + k")
    "d": "क", "Dk": "क", "[k": "ख", "x": "ग", "Xk": "ग", "?k": "घ", "³": "ङ",
    "p": "च", "Pk": "च", "N": "छ", "t": "ज", "Tk": "ज", ">": "झ", "¥": "ञ",
    "V": "ट", "B": "ठ", "M": "ड", "<": "ढ", ".k": "ण",
    "r": "त", "Rk": "त", "Fk": "थ", "n": "द", "/k": "ध", "u": "न", "Uk": "न",
    "i": "प", "Ik": "प", "Q": "फ", "c": "ब", "Ck": "ब", "Hk": "भ", "e": "म", "Ek": "म",
    ";": "य", "j": "र", "y": "ल", "Yk": "ल", "G": "ळ", "o": "व", "Ok": "व",
    "'k": "श", '"k': "ष", "l": "स", "Lk": "स", "g": "ह",
    # nukta forms
    "M+": "ड़", "<+": "ढ़", "d+": "क़", "[+k": "ख़", "x+": "ग़", "t+": "ज़", "Q+": "फ़",
    # conjunct glyphs
    "{k": "क्ष", "K": "ज्ञ", "=": "त्र", "J": "श्र", "|": "द्य", "Ø": "क्र",
    "Ý": "फ्र", "Ñ": "कृ", "Ùk": "त्त", "}": "द्व", "#": "रु", "$": "रू",
    # half forms
    "D": "क्", "[": "ख्", "X": "ग्", "?": "घ्", "P": "च्", "T": "ज्", "R": "त्",
    "F": "थ्", "/": "ध्", "U": "न्", "I": "प्", "\u00b6": "फ्", "C": "ब्", "H": "भ्",
    "E": "म्", "\u00b8": "य्", "Y": "ल्", "O": "व्", "'": "श्", '"': "ष्", "L": "स्",
    "{": "क्ष्", "Ù": "त्त्",
    # punctuation
    "&": "-", "\\": "?", "\u00bc": "(", "\u00bd": ")", "]": ",",
    "@": "/", "^": "\u2018", "*": "\u2019", "\u00df": "\u201c", "\u00de": "\u201d",
    # more conjunct glyphs / misc
    ")": "द्ध", "`": "ृ", "\u00ed": "द्द", "\u00ea": "ट्ट", "\u00e7": "प्र", "\u00b1": REPH + "ं",
    "\u00e0": "ह्न", "\u00e1": "ह्य", "\u00e2": "ह्र", "\u00e3": "ह्म",
}
_MAX_KEY = max(len(k) for k in KRUTI_MAP)

_CONS = frozenset(chr(c) for c in range(0x0915, 0x093A)) | frozenset(
    chr(c) for c in range(0x0958, 0x0960)
)
_MATRAS = frozenset("ािीुूृेैोौंँॉॅः़")
_LABEL_RE = re.compile(r"\((?:[A-Za-z]{1,4}|\d{1,2})\)")  # (a) (B) (iv) (1) stay as-is
_QUOTED_LATIN_RE = re.compile(r'"[a-z]{2,}(?: [a-z]+)*"(?=[\s,.)]|$)')
_CAPS_TOKEN_RE = re.compile(r"[A-Z]+(?![A-Za-z])")


def _move_i_matra(text: str) -> str:
    """Kruti types the short-i sign *before* the consonant; Unicode puts it after."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "ि" and i + 1 < n and text[i + 1] in _CONS:
            end = i + 1
            while end + 2 < n and text[end + 1] == "्" and text[end + 2] in _CONS:
                end += 2
            while end + 1 < n and text[end + 1] == "़":
                end += 1
            out.append(text[i + 1 : end + 1])
            out.append("ि")
            i = end + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _move_reph(text: str) -> str:
    """Kruti types reph *after* the syllable; Unicode puts it before the cluster."""
    while REPH in text:
        i = text.index(REPH)
        j = i - 1
        while j >= 0 and text[j] in _MATRAS:
            j -= 1
        k = max(j, 0)
        while k >= 2 and text[k - 1] == "्" and text[k - 2] in _CONS:
            k -= 2
        text = text[:k] + "र्" + text[k:i] + text[i + 1 :]
    return text


def kruti_to_unicode(text: str) -> str:
    out: list[str] = []
    i, n = 0, len(text)
    protected_end = -1
    while i < n:
        ch = text[i]
        prev = text[i - 1] if i else " "
        nxt = text[i + 1] if i + 1 < n else " "

        # option labels such as (a), (iv), (1) are plain Latin text
        if ch == "(":
            m = _LABEL_RE.match(text, i)
            if m:
                out.append(m.group(0))
                i = m.end()
                continue
        # quoted Latin words, e.g. the code-language puzzle:  "sun shines brightly"
        if ch == '"' and prev in " \t\n(":
            m = _QUOTED_LATIN_RE.match(text, i)
            if m:
                out.append(m.group(0))
                i = m.end()
                protected_end = i
                continue
        # stand-alone capital letters / all-caps tokens are names, variables, roman
        # numerals or letter-series (A, P, II, MQNRO ...), not Kruti text
        if ch.isascii() and ch.isupper() and not prev.isalpha():
            m = _CAPS_TOKEN_RE.match(text, i)
            if m and (len(m.group(0)) > 1 or (prev in " \t\n(," and nxt in " \t\n),:")):
                out.append(m.group(0))
                i = m.end()
                protected_end = i
                continue
        # context-dependent characters
        if ch == "A" and i > 0 and prev not in " \t\n(" and nxt in " \t\n*":
            out.append("।")
            i += 1
            continue
        if ch == "?" and prev in " \t\n" and nxt in " \t\n":  # a real question mark
            out.append("?")
            i += 1
            continue
        if ch == "%":
            if prev.isdigit():
                out.append("%")
            elif prev.isalpha():
                out.append("ः")
            else:
                out.append(":")
            i += 1
            continue
        if ch == "," and text[i : i + 2] != ",s":
            # In Kruti "," is the vowel ए (the real comma is "]"); keep it only in
            # "(a), (b)" lists, numbers (2,000 / 5, 15) and after protected tokens.
            keep = prev == ")" or prev.isdigit() or protected_end == i
            out.append("," if keep else "ए")
            i += 1
            continue
        if ch == ":" and (prev.isalpha() or (nxt.isascii() and nxt.isalpha())):
            out.append("रू")  # ds :i -> के रूप ; 'kq: -> शुरू
            i += 1
            continue
        if ch == "." and text[i : i + 2] != ".k":
            out.append("ण्" if (nxt.isascii() and nxt.isalpha()) or nxt in ";<>" else ".")
            i += 1
            continue

        for size in range(min(_MAX_KEY, n - i), 0, -1):
            piece = text[i : i + size]
            if piece in KRUTI_MAP:
                out.append(KRUTI_MAP[piece])
                i += size
                break
        else:
            out.append(ch)
            i += 1

    result = "".join(out)
    result = _move_i_matra(result)
    result = _move_reph(result)
    for wrong, right in (("आॉ", "ऑ"), ("ाॉ", "ॉ"), ("ाे", "ो"), ("ाै", "ौ")):
        result = result.replace(wrong, right)
    result = re.sub(r"(?<=[\u0900-\u097F])0", "०", result)  # "ch0" -> "बी०"
    result = re.sub(r"ं([ेैोौ])", r"\1ं", result)  # "eas" typed as म+ं+े -> में
    result = re.sub(r"\s+(?=[\u093e-\u094d\u0901-\u0903])", "", result)  # stray gaps in words
    return result
