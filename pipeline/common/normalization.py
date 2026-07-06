from __future__ import annotations

import re
import unicodedata
from collections import Counter


_PUNCT_OR_SEPARATOR = re.compile(r"[\W_]+", re.UNICODE)
_MULTISPACE = re.compile(r"\s+", re.UNICODE)

_SCRIPT_MARKERS: tuple[tuple[str, str], ...] = (
    ("LATIN", "Latin"),
    ("CYRILLIC", "Cyrillic"),
    ("GREEK", "Greek"),
    ("ARABIC", "Arabic"),
    ("HEBREW", "Hebrew"),
    ("DEVANAGARI", "Devanagari"),
    ("HANGUL", "Hangul"),
    ("HIRAGANA", "Hiragana"),
    ("KATAKANA", "Katakana"),
    ("CJK UNIFIED IDEOGRAPH", "Han"),
    ("THAI", "Thai"),
)


def normalize_title_for_lookup(value: str) -> str:
    """Normalize only for lookup; do not transliterate or strip diacritics."""
    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = _PUNCT_OR_SEPARATOR.sub(" ", normalized)
    normalized = _MULTISPACE.sub(" ", normalized).strip()
    return normalized


def compact_normalized_title(value: str) -> str:
    return normalize_title_for_lookup(value).replace(" ", "")


def detect_script_bucket(value: str) -> str:
    counts: Counter[str] = Counter()
    for char in value:
        if char.isspace() or char.isdigit():
            continue
        category = unicodedata.category(char)
        if category.startswith(("P", "S")):
            continue

        try:
            name = unicodedata.name(char)
        except ValueError:
            continue

        matched = False
        for marker, label in _SCRIPT_MARKERS:
            if marker in name:
                counts[label] += 1
                matched = True
                break

        if not matched and category.startswith(("L", "M")):
            counts["Other"] += 1

    if not counts:
        return "Unknown"
    if len(counts) > 1:
        return "Mixed"
    return next(iter(counts))
