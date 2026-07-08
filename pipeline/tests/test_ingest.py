import json
from pathlib import Path

import pytest

from ingest import run_ingest


def write_ndjson(path: Path, records: list[object]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            if isinstance(record, str):
                handle.write(record + "\n")
            else:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_output(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def test_run_ingest_writes_canonical_records_and_summary(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    input_path = tmp_path / "source.ndjson"
    output_path = tmp_path / "canonical.ndjson"
    summary_path = tmp_path / "summary.json"
    write_ndjson(
        input_path,
        [
            {"id": 1, "original_title": "L'Amour à vingt ans", "video": False, "popularity": 17.25},
            {"id": 2, "original_title": "Nosferatu", "video": False, "popularity": 4},
            {"id": 3, "original_title": "Sesame Street: Elmo Loves You!", "video": True},
        ],
    )

    summary = run_ingest(input_path=input_path, output_path=output_path, summary_path=summary_path)

    records = load_output(output_path)
    assert [record["tmdb_id"] for record in records] == [1, 2, 3]
    assert records[0]["original_title"] == "L'Amour à vingt ans"
    assert records[0]["display_title"] == "L'Amour à vingt ans"
    assert records[0]["normalized_title"] == "l amour à vingt ans"
    assert records[0]["normalized_compact_title"] == "lamouràvingtans"
    assert records[0]["script_bucket"] == "Latin"
    assert records[0]["popularity"] == 17.25
    assert records[1]["normalized_title"] == "nosferatu"
    assert records[1]["script_bucket"] == "Latin"
    assert records[1]["popularity"] == 4.0
    assert records[2]["is_video"] is True
    assert records[2]["popularity"] == 0.0

    assert summary == {
        "source_path": str(input_path),
        "output_path": str(output_path),
        "summary_path": str(summary_path),
        "processed_records": 3,
        "written_records": 3,
        "skipped_records": 0,
        "filtered_records": 0,
        "malformed_lines": 0,
    }
    assert json.loads(summary_path.read_text(encoding="utf-8")) == summary

    captured = capsys.readouterr()
    assert "processed_records=3" in captured.out
    assert "malformed_lines=0" in captured.out


def test_run_ingest_reports_malformed_lines_and_skips_invalid_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "source.ndjson"
    output_path = tmp_path / "canonical.ndjson"
    summary_path = tmp_path / "summary.json"
    write_ndjson(
        input_path,
        [
            {"id": 10, "original_title": "Dracula", "video": False},
            '{"id": 11, "original_title": "Broken"',
            {"id": "oops", "original_title": "Bad ID", "video": False},
            {"id": 12, "video": False},
        ],
    )

    summary = run_ingest(input_path=input_path, output_path=output_path, summary_path=summary_path)

    records = load_output(output_path)
    assert [record["tmdb_id"] for record in records] == [10]
    assert summary["processed_records"] == 4
    assert summary["written_records"] == 1
    assert summary["skipped_records"] == 2
    assert summary["filtered_records"] == 0
    assert summary["malformed_lines"] == 1

    captured = capsys.readouterr()
    assert "malformed line 2" in captured.err
    assert "skipped invalid record on line 3" in captured.err
    assert "skipped invalid record on line 4" in captured.err


def test_run_ingest_is_deterministic_for_identical_input(tmp_path: Path) -> None:
    input_path = tmp_path / "source.ndjson"
    output_a = tmp_path / "canonical-a.ndjson"
    output_b = tmp_path / "canonical-b.ndjson"
    summary_a = tmp_path / "summary-a.json"
    summary_b = tmp_path / "summary-b.json"
    write_ndjson(
        input_path,
        [
            {"id": 21, "original_title": "The Chase", "video": False},
            {"id": 22, "original_title": "Chaser", "video": False},
        ],
    )

    run_ingest(input_path=input_path, output_path=output_a, summary_path=summary_a)
    run_ingest(input_path=input_path, output_path=output_b, summary_path=summary_b)

    assert output_a.read_text(encoding="utf-8") == output_b.read_text(encoding="utf-8")
    summary_a_data = json.loads(summary_a.read_text(encoding="utf-8"))
    summary_b_data = json.loads(summary_b.read_text(encoding="utf-8"))
    assert summary_a_data["processed_records"] == summary_b_data["processed_records"] == 2
    assert summary_a_data["written_records"] == summary_b_data["written_records"] == 2
    assert summary_a_data["skipped_records"] == summary_b_data["skipped_records"] == 0
    assert summary_a_data["filtered_records"] == summary_b_data["filtered_records"] == 0
    assert summary_a_data["malformed_lines"] == summary_b_data["malformed_lines"] == 0


def test_run_ingest_filters_non_matching_script_buckets(tmp_path: Path) -> None:
    input_path = tmp_path / "source.ndjson"
    output_path = tmp_path / "canonical.ndjson"
    summary_path = tmp_path / "summary.json"
    write_ndjson(
        input_path,
        [
            {"id": 1, "original_title": "Dracula", "video": False},
            {"id": 2, "original_title": "1234 !!!", "video": False},
            {"id": 3, "original_title": "Nosferatu", "video": False},
        ],
    )

    summary = run_ingest(
        input_path=input_path,
        output_path=output_path,
        summary_path=summary_path,
        allowed_script_buckets={"Latin"},
    )

    records = load_output(output_path)
    assert [record["tmdb_id"] for record in records] == [1, 3]
    assert summary["written_records"] == 2
    assert summary["filtered_records"] == 1


def test_run_ingest_filters_titles_below_min_popularity(tmp_path: Path) -> None:
    input_path = tmp_path / "source.ndjson"
    output_path = tmp_path / "canonical.ndjson"
    summary_path = tmp_path / "summary.json"
    write_ndjson(
        input_path,
        [
            {"id": 1, "original_title": "Dracula", "video": False, "popularity": 3.2},
            {"id": 2, "original_title": "Nosferatu", "video": False, "popularity": 0.8},
            {"id": 3, "original_title": "The Chase", "video": False, "popularity": 1.0},
        ],
    )

    summary = run_ingest(
        input_path=input_path,
        output_path=output_path,
        summary_path=summary_path,
        allowed_script_buckets={"Latin"},
        min_popularity=1.0,
    )

    records = load_output(output_path)
    assert [record["tmdb_id"] for record in records] == [1, 3]
    assert summary["written_records"] == 2
    assert summary["filtered_records"] == 1
