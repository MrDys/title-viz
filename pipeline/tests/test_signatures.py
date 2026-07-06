import json
from pathlib import Path

import pytest

from signatures import run_signature_stage


def write_canonical_records(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_ndjson(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def test_run_signature_stage_writes_tmdb_keyed_signatures(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    input_path = tmp_path / "canonical.ndjson"
    output_path = tmp_path / "signatures.ndjson"
    summary_path = tmp_path / "summary.json"
    write_canonical_records(
        input_path,
        [
            {
                "tmdb_id": 10,
                "original_title": "The Chase",
                "display_title": "The Chase",
                "normalized_title": "the chase",
                "normalized_compact_title": "thechase",
                "script_bucket": "Latin",
                "is_video": False,
            },
            {
                "tmdb_id": 11,
                "original_title": "ドラキュラ",
                "display_title": "ドラキュラ",
                "normalized_title": "ドラキュラ",
                "normalized_compact_title": "ドラキュラ",
                "script_bucket": "Katakana",
                "is_video": False,
            },
        ],
    )

    summary = run_signature_stage(
        input_path=input_path,
        output_path=output_path,
        summary_path=summary_path,
        num_perm=32,
        shingle_size=3,
    )

    rows = load_ndjson(output_path)
    assert [row["tmdb_id"] for row in rows] == [10, 11]
    assert rows[0]["script_bucket"] == "Latin"
    assert len(rows[0]["hash_values"]) == 32
    assert rows[1]["script_bucket"] == "Katakana"
    assert rows[1]["num_perm"] == 32

    assert summary["processed_records"] == 2
    assert summary["written_records"] == 2
    assert summary["skipped_records"] == 0
    assert json.loads(summary_path.read_text(encoding="utf-8")) == summary

    captured = capsys.readouterr()
    assert "written_records=2" in captured.out


def test_run_signature_stage_skips_empty_compact_titles(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    input_path = tmp_path / "canonical.ndjson"
    output_path = tmp_path / "signatures.ndjson"
    summary_path = tmp_path / "summary.json"
    write_canonical_records(
        input_path,
        [
            {
                "tmdb_id": 12,
                "original_title": "!!!",
                "display_title": "!!!",
                "normalized_title": "",
                "normalized_compact_title": "",
                "script_bucket": "Unknown",
                "is_video": False,
            }
        ],
    )

    summary = run_signature_stage(
        input_path=input_path,
        output_path=output_path,
        summary_path=summary_path,
        num_perm=16,
        shingle_size=3,
    )

    assert load_ndjson(output_path) == []
    assert summary["written_records"] == 0
    assert summary["skipped_records"] == 1

    captured = capsys.readouterr()
    assert "skipped invalid signature input for tmdb_id=12" in captured.err


def test_run_signature_stage_is_deterministic(tmp_path: Path) -> None:
    input_path = tmp_path / "canonical.ndjson"
    output_a = tmp_path / "signatures-a.ndjson"
    output_b = tmp_path / "signatures-b.ndjson"
    summary_a = tmp_path / "summary-a.json"
    summary_b = tmp_path / "summary-b.json"
    write_canonical_records(
        input_path,
        [
            {
                "tmdb_id": 13,
                "original_title": "Chaser",
                "display_title": "Chaser",
                "normalized_title": "chaser",
                "normalized_compact_title": "chaser",
                "script_bucket": "Latin",
                "is_video": False,
            }
        ],
    )

    run_signature_stage(input_path, output_a, summary_a, num_perm=32, shingle_size=3)
    run_signature_stage(input_path, output_b, summary_b, num_perm=32, shingle_size=3)

    assert output_a.read_text(encoding="utf-8") == output_b.read_text(encoding="utf-8")
