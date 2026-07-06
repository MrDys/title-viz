from similarity import (
    build_stem_document_frequencies,
    character_ngram_jaccard,
    title_similarity_score,
)


def test_character_ngram_jaccard_scores_known_pairs() -> None:
    assert character_ngram_jaccard("thechase", "chaser", shingle_size=3) == 0.428571
    assert character_ngram_jaccard("dracula", "dracula", shingle_size=3) == 1.0
    assert character_ngram_jaccard("dracula", "nosferatu", shingle_size=3) == 0.0


def test_character_ngram_jaccard_handles_short_titles() -> None:
    assert character_ngram_jaccard("it", "it", shingle_size=3) == 1.0
    assert character_ngram_jaccard("it", "at", shingle_size=3) == 0.0


def test_title_similarity_score_keeps_close_lexical_variants() -> None:
    corpus = [
        "the search",
        "the searchers",
        "searching for bobby fischer",
        "lisa",
        "shalako",
    ]
    document_frequencies = build_stem_document_frequencies(corpus)

    search_score = title_similarity_score(
        "the search",
        "the searchers",
        left_compact_title="thesearch",
        right_compact_title="thesearchers",
        document_frequencies=document_frequencies,
        corpus_size=len(corpus),
    )
    searching_score = title_similarity_score(
        "the search",
        "searching for bobby fischer",
        left_compact_title="thesearch",
        right_compact_title="searchingforbobbyfischer",
        document_frequencies=document_frequencies,
        corpus_size=len(corpus),
    )

    assert search_score > 0.55
    assert searching_score > 0.3
    assert search_score > searching_score


def test_title_similarity_score_rejects_weak_token_bridges() -> None:
    corpus = [
        "lisa",
        "shalako",
        "the italian job",
        "rango",
    ]
    document_frequencies = build_stem_document_frequencies(corpus)

    assert (
        title_similarity_score(
            "lisa",
            "shalako",
            left_compact_title="lisa",
            right_compact_title="shalako",
            document_frequencies=document_frequencies,
            corpus_size=len(corpus),
        )
        == 0.0
    )
