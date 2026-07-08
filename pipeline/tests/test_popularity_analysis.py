import json
from pathlib import Path

from release.popularity_analysis import analyze_popularity_thresholds


def write_ndjson(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def test_analyze_popularity_thresholds_filters_to_latin_non_video_records(tmp_path: Path) -> None:
    input_path = tmp_path / "source.ndjson"
    write_ndjson(
        input_path,
        [
            {"id": 1, "original_title": "Dracula", "popularity": 4.0, "video": False},
            {"id": 2, "original_title": "Nosferatu", "popularity": 0.4, "video": False},
            {"id": 3, "original_title": "Dracula 2000", "popularity": 1.0, "video": True},
            {"id": 4, "original_title": "1234 !!!", "popularity": 99.0, "video": False},
        ],
    )

    analysis = analyze_popularity_thresholds(
        input_path=input_path,
        thresholds=[0.5, 1.0, 5.0],
        allowed_script_buckets=("Latin",),
    )

    assert analysis["total_records"] == 4
    assert analysis["matching_script_records"] == 3
    assert analysis["non_video_records_with_matching_script"] == 2
    assert analysis["eligible_records"] == 2
    assert analysis["eligible_popularity_sum"] == 4.4
    assert analysis["thresholds"] == [
        {
            "threshold": 0.5,
            "matching_titles": 1,
            "retention_vs_eligible": 0.5,
            "retention_vs_total": 0.25,
            "matching_popularity_sum": 4.0,
        },
        {
            "threshold": 1.0,
            "matching_titles": 1,
            "retention_vs_eligible": 0.5,
            "retention_vs_total": 0.25,
            "matching_popularity_sum": 4.0,
        },
        {
            "threshold": 5.0,
            "matching_titles": 0,
            "retention_vs_eligible": 0.0,
            "retention_vs_total": 0.0,
            "matching_popularity_sum": 0.0,
        },
    ]
