from __future__ import annotations

import math
import re

from signatures import make_character_shingles

_STOPWORDS = {
    "a",
    "an",
    "and",
    "at",
    "by",
    "da",
    "de",
    "del",
    "des",
    "di",
    "el",
    "for",
    "from",
    "ii",
    "iii",
    "in",
    "la",
    "las",
    "le",
    "los",
    "of",
    "on",
    "part",
    "the",
    "to",
    "un",
    "une",
    "with",
    "y",
}
_TOKEN_PATTERN = re.compile(r"[\w']+", re.UNICODE)


def character_ngram_jaccard(left: str, right: str, *, shingle_size: int = 3) -> float:
    left_shingles = set(make_character_shingles(left, shingle_size))
    right_shingles = set(make_character_shingles(right, shingle_size))

    if not left_shingles and not right_shingles:
        return 1.0
    if not left_shingles or not right_shingles:
        return 0.0

    intersection = left_shingles & right_shingles
    union = left_shingles | right_shingles
    return round(len(intersection) / len(union), 6)


def title_tokens(value: str) -> list[str]:
    return [token for token in _TOKEN_PATTERN.findall(value.casefold()) if token]


def title_terms(value: str) -> list[str]:
    terms: list[str] = []
    for token in title_tokens(value):
        if len(token) <= 2 or token in _STOPWORDS or token.isdigit():
            continue
        terms.append(token)
    return terms


def title_stems(value: str) -> list[str]:
    stems: list[str] = []
    for token in title_terms(value):
        stems.append(_stem_token(token))
    return stems


def build_stem_document_frequencies(values: list[str]) -> dict[str, int]:
    document_frequencies: dict[str, int] = {}
    for value in values:
        seen = set(title_stems(value))
        for stem in seen:
            document_frequencies[stem] = document_frequencies.get(stem, 0) + 1
    return document_frequencies


def title_similarity_score(
    left_title: str,
    right_title: str,
    *,
    left_compact_title: str,
    right_compact_title: str,
    document_frequencies: dict[str, int],
    corpus_size: int,
    shingle_size: int = 3,
) -> float:
    character_score = character_ngram_jaccard(left_compact_title, right_compact_title, shingle_size=shingle_size)
    left_terms = title_terms(left_title)
    right_terms = title_terms(right_title)
    left_stems = title_stems(left_title)
    right_stems = title_stems(right_title)
    weighted_overlap = _weighted_stem_overlap(left_stems, right_stems, document_frequencies, corpus_size)
    shared_anchor = _shared_anchor_strength(left_stems, right_stems, document_frequencies, corpus_size)
    family_anchor = _lexical_family_strength(left_terms, right_terms, document_frequencies, corpus_size)
    structural_bonus = _structural_bonus(
        left_title,
        right_title,
        left_compact_title=left_compact_title,
        right_compact_title=right_compact_title,
        left_stems=left_stems,
        right_stems=right_stems,
        family_anchor=family_anchor,
    )

    if not _passes_anchor_gate(
        character_score=character_score,
        weighted_overlap=weighted_overlap,
        shared_anchor=shared_anchor,
        family_anchor=family_anchor,
        structural_bonus=structural_bonus,
    ):
        return 0.0

    score = (character_score * 0.58) + (weighted_overlap * 0.32) + structural_bonus
    if shared_anchor >= 2.1:
        score += 0.04
    if family_anchor >= 1.4:
        score += 0.04
    return round(min(score, 1.0), 6)


def _passes_anchor_gate(
    *,
    character_score: float,
    weighted_overlap: float,
    shared_anchor: float,
    family_anchor: float,
    structural_bonus: float,
) -> bool:
    if character_score >= 0.72:
        return True
    if weighted_overlap >= 0.56 and shared_anchor >= 1.45:
        return True
    if character_score >= 0.42 and shared_anchor >= 1.1:
        return True
    if family_anchor >= 1.3 and character_score >= 0.15:
        return True
    if structural_bonus >= 0.12 and (character_score >= 0.34 or weighted_overlap >= 0.28):
        return True
    return False


def _structural_bonus(
    left_title: str,
    right_title: str,
    *,
    left_compact_title: str,
    right_compact_title: str,
    left_stems: list[str],
    right_stems: list[str],
    family_anchor: float,
) -> float:
    bonus = 0.0
    if left_stems and right_stems and left_stems[0] == right_stems[0]:
        bonus += 0.08
    if left_stems and right_stems and left_stems[-1] == right_stems[-1]:
        bonus += 0.03
    if abs(len(title_tokens(left_title)) - len(title_tokens(right_title))) <= 1:
        bonus += 0.02
    if left_compact_title in right_compact_title or right_compact_title in left_compact_title:
        bonus += 0.06
    if family_anchor >= 1.3:
        bonus += 0.05
    return bonus


def _weighted_stem_overlap(
    left_stems: list[str],
    right_stems: list[str],
    document_frequencies: dict[str, int],
    corpus_size: int,
) -> float:
    left_set = set(left_stems)
    right_set = set(right_stems)
    if not left_set or not right_set:
        return 0.0

    common = left_set & right_set
    union = left_set | right_set
    if not common:
        return 0.0

    common_weight = sum(_stem_weight(stem, document_frequencies, corpus_size) for stem in common)
    union_weight = sum(_stem_weight(stem, document_frequencies, corpus_size) for stem in union)
    if union_weight == 0:
        return 0.0
    return round(common_weight / union_weight, 6)


def _shared_anchor_strength(
    left_stems: list[str],
    right_stems: list[str],
    document_frequencies: dict[str, int],
    corpus_size: int,
) -> float:
    common = set(left_stems) & set(right_stems)
    if not common:
        return 0.0
    return max(_stem_weight(stem, document_frequencies, corpus_size) for stem in common)


def _lexical_family_strength(
    left_terms: list[str],
    right_terms: list[str],
    document_frequencies: dict[str, int],
    corpus_size: int,
) -> float:
    best = 0.0
    for left in left_terms:
        for right in right_terms:
            if left == right:
                continue
            if not _looks_like_word_family(left, right):
                continue
            strength = max(
                _stem_weight(_stem_token(left), document_frequencies, corpus_size),
                _stem_weight(_stem_token(right), document_frequencies, corpus_size),
            )
            best = max(best, strength)
    return best


def _looks_like_word_family(left: str, right: str) -> bool:
    shorter, longer = sorted((left, right), key=len)
    if len(shorter) < 4:
        return False
    if longer.startswith(shorter) or shorter.startswith(longer):
        return True
    if left[:4] == right[:4] and character_ngram_jaccard(left, right, shingle_size=2) >= 0.34:
        return True
    return False


def _stem_weight(stem: str, document_frequencies: dict[str, int], corpus_size: int) -> float:
    document_frequency = document_frequencies.get(stem, 0)
    return math.log((corpus_size + 1) / (document_frequency + 1)) + 1.0


def _stem_token(token: str) -> str:
    if len(token) <= 4:
        return token
    if token.endswith("ies") and len(token) > 5:
        return token[:-3] + "y"
    for suffix in ("ers", "ing", "ies", "ied", "ed", "es", "er", "s"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)]
    return token
