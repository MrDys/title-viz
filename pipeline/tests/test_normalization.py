from common.normalization import detect_script_bucket, normalize_title_for_lookup


def test_normalize_title_for_lookup_preserves_non_latin_scripts() -> None:
    assert normalize_title_for_lookup("ドラキュラ") == "ドラキュラ"
    assert normalize_title_for_lookup("Дракула") == "дракула"


def test_normalize_title_for_lookup_removes_punctuation_and_collapses_spaces() -> None:
    assert normalize_title_for_lookup("  The-Chase!!!  ") == "the chase"
    assert normalize_title_for_lookup("L'Amour à vingt ans") == "l amour à vingt ans"


def test_detect_script_bucket_handles_mixed_and_unknown_cases() -> None:
    assert detect_script_bucket("Dracula") == "Latin"
    assert detect_script_bucket("ドラキュラ") == "Katakana"
    assert detect_script_bucket("Dracula ドラキュラ") == "Mixed"
    assert detect_script_bucket("1234 !!!") == "Unknown"
