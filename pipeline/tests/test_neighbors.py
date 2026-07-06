import json
from pathlib import Path

from neighbors import run_neighbor_stage


def write_candidate_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_ndjson(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def candidate_row(
    tmdb_id: int,
    normalized_compact_title: str,
    original_title: str,
    candidates: list[dict],
    normalized_title: str | None = None,
) -> dict:
    return {
        "tmdb_id": tmdb_id,
        "original_title": original_title,
        "display_title": original_title,
        "normalized_title": normalized_title or normalized_compact_title,
        "normalized_compact_title": normalized_compact_title,
        "script_bucket": "Latin",
        "candidate_k": 10,
        "candidates": candidates,
    }


def test_run_neighbor_stage_scores_candidates_and_applies_top_k_plus_floor(tmp_path: Path) -> None:
    input_path = tmp_path / "candidates.ndjson"
    output_path = tmp_path / "neighbors.ndjson"
    summary_path = tmp_path / "summary.json"
    write_candidate_rows(
        input_path,
        [
            candidate_row(
                1,
                "thechase",
                "The Chase",
                [
                    {
                        "tmdb_id": 2,
                        "original_title": "Chaser",
                        "display_title": "Chaser",
                        "normalized_title": "chaser",
                        "normalized_compact_title": "chaser",
                        "script_bucket": "Latin",
                    },
                    {
                        "tmdb_id": 3,
                        "original_title": "The Chaser",
                        "display_title": "The Chaser",
                        "normalized_title": "the chaser",
                        "normalized_compact_title": "thechaser",
                        "script_bucket": "Latin",
                    },
                ],
                normalized_title="the chase",
            ),
            candidate_row(
                2,
                "chaser",
                "Chaser",
                [
                    {
                        "tmdb_id": 1,
                        "original_title": "The Chase",
                        "display_title": "The Chase",
                        "normalized_title": "the chase",
                        "normalized_compact_title": "thechase",
                        "script_bucket": "Latin",
                    }
                ],
                normalized_title="chaser",
            ),
        ],
    )

    summary = run_neighbor_stage(
        input_path=input_path,
        output_path=output_path,
        summary_path=summary_path,
        shingle_size=3,
        top_k=1,
        similarity_floor=0.3,
    )

    rows = load_ndjson(output_path)
    assert [row["tmdb_id"] for row in rows] == [1, 2]
    assert len(rows[0]["neighbors"]) == 1
    assert rows[0]["neighbors"][0]["tmdb_id"] == 3
    assert rows[0]["neighbors"][0]["exact_similarity"] > 0.55
    assert len(rows[1]["neighbors"]) == 1
    assert rows[1]["neighbors"][0]["tmdb_id"] == 1
    assert rows[1]["neighbors"][0]["exact_similarity"] > 0.3
    assert rows[0]["similarity_semantics"] == "title-text-resemblance"
    assert summary["written_records"] == 2


def test_run_neighbor_stage_rejects_broad_unanchored_matches(tmp_path: Path) -> None:
    input_path = tmp_path / "candidates.ndjson"
    output_path = tmp_path / "neighbors.ndjson"
    summary_path = tmp_path / "summary.json"
    write_candidate_rows(
        input_path,
        [
            candidate_row(
                1,
                "lisa",
                "Lisa",
                [
                    {
                        "tmdb_id": 2,
                        "original_title": "Shalako",
                        "display_title": "Shalako",
                        "normalized_title": "shalako",
                        "normalized_compact_title": "shalako",
                        "script_bucket": "Latin",
                    },
                    {
                        "tmdb_id": 3,
                        "original_title": "Liza",
                        "display_title": "Liza",
                        "normalized_title": "liza",
                        "normalized_compact_title": "liza",
                        "script_bucket": "Latin",
                    },
                ],
                normalized_title="lisa",
            ),
        ],
    )

    run_neighbor_stage(
        input_path=input_path,
        output_path=output_path,
        summary_path=summary_path,
        shingle_size=3,
        top_k=5,
        similarity_floor=0.2,
    )

    rows = load_ndjson(output_path)
    assert rows[0]["neighbors"] == []


def test_run_neighbor_stage_is_deterministic(tmp_path: Path) -> None:
    input_path = tmp_path / "candidates.ndjson"
    output_a = tmp_path / "neighbors-a.ndjson"
    output_b = tmp_path / "neighbors-b.ndjson"
    summary_a = tmp_path / "summary-a.json"
    summary_b = tmp_path / "summary-b.json"
    write_candidate_rows(
        input_path,
        [
            candidate_row(
                1,
                "dracula",
                "Dracula",
                [
                    {
                        "tmdb_id": 2,
                        "original_title": "Dracul",
                        "display_title": "Dracul",
                        "normalized_title": "dracul",
                        "normalized_compact_title": "dracul",
                        "script_bucket": "Latin",
                    }
                ],
            )
        ],
    )

    run_neighbor_stage(input_path, output_a, summary_a, shingle_size=3, top_k=3, similarity_floor=0.1)
    run_neighbor_stage(input_path, output_b, summary_b, shingle_size=3, top_k=3, similarity_floor=0.1)

    assert output_a.read_text(encoding="utf-8") == output_b.read_text(encoding="utf-8")
