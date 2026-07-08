import json
from pathlib import Path

from candidates import run_candidate_stage


def write_signature_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_ndjson(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def signature_row(
    tmdb_id: int,
    normalized_compact_title: str,
    script_bucket: str,
    hash_values: list[int],
    original_title: str,
) -> dict:
    return {
        "tmdb_id": tmdb_id,
        "original_title": original_title,
        "display_title": original_title,
        "normalized_title": normalized_compact_title,
        "normalized_compact_title": normalized_compact_title,
        "script_bucket": script_bucket,
        "num_perm": len(hash_values),
        "shingle_size": 3,
        "shingles": sorted({normalized_compact_title[i : i + 3] for i in range(max(len(normalized_compact_title) - 2, 1))}),
        "hash_values": hash_values,
    }


def test_run_candidate_stage_emits_bounded_tmdb_keyed_candidates(tmp_path: Path) -> None:
    input_path = tmp_path / "signatures.ndjson"
    output_path = tmp_path / "candidates.ndjson"
    summary_path = tmp_path / "summary.json"
    rows = [
        signature_row(1, "thechase", "Latin", [1, 2, 3, 4], "The Chase"),
        signature_row(2, "chaser", "Latin", [1, 2, 3, 5], "Chaser"),
        signature_row(3, "dracula", "Latin", [9, 9, 9, 9], "Dracula"),
        signature_row(4, "nosferatu", "Latin", [7, 7, 7, 7], "Nosferatu"),
    ]
    write_signature_rows(input_path, rows)

    summary = run_candidate_stage(
        input_path=input_path,
        output_path=output_path,
        summary_path=summary_path,
        candidate_k=3,
    )

    records = load_ndjson(output_path)
    assert [record["tmdb_id"] for record in records] == [1, 2, 3, 4]
    record_1 = records[0]
    assert record_1["script_bucket"] == "Latin"
    assert record_1["normalized_title"] == "thechase"
    assert [item["tmdb_id"] for item in record_1["candidates"]] == [2]
    assert record_1["candidates"][0]["normalized_title"] == "chaser"
    assert all(item["script_bucket"] == "Latin" for item in record_1["candidates"])
    assert records[3]["candidates"] == []
    assert summary["written_records"] == 4


def test_run_candidate_stage_is_deterministic(tmp_path: Path) -> None:
    input_path = tmp_path / "signatures.ndjson"
    output_a = tmp_path / "candidates-a.ndjson"
    output_b = tmp_path / "candidates-b.ndjson"
    summary_a = tmp_path / "summary-a.json"
    summary_b = tmp_path / "summary-b.json"
    rows = [
        signature_row(1, "thechase", "Latin", [1, 2, 3, 4], "The Chase"),
        signature_row(2, "chaser", "Latin", [1, 2, 3, 5], "Chaser"),
    ]
    write_signature_rows(input_path, rows)

    run_candidate_stage(input_path, output_a, summary_a, candidate_k=3)
    run_candidate_stage(input_path, output_b, summary_b, candidate_k=3)

    assert output_a.read_text(encoding="utf-8") == output_b.read_text(encoding="utf-8")
