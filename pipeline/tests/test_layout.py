import json
from pathlib import Path

from layout import run_layout_stage


def write_neighbor_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_ndjson(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def neighbor_row(
    tmdb_id: int,
    original_title: str,
    neighbors: list[dict],
    *,
    script_bucket: str = "Latin",
    popularity: float = 0.0,
    top_k: int = 3,
    similarity_floor: float = 0.2,
) -> dict:
    normalized_title = original_title.casefold().replace(" ", "")
    return {
        "tmdb_id": tmdb_id,
        "original_title": original_title,
        "display_title": original_title,
        "normalized_title": normalized_title,
        "normalized_compact_title": normalized_title,
        "script_bucket": script_bucket,
        "popularity": popularity,
        "similarity_semantics": "title-text-resemblance",
        "top_k": top_k,
        "similarity_floor": similarity_floor,
        "neighbors": neighbors,
    }


def test_run_layout_stage_emits_tmdb_keyed_coordinates_and_summary(tmp_path: Path) -> None:
    input_path = tmp_path / "neighbors.ndjson"
    output_path = tmp_path / "layout.ndjson"
    summary_path = tmp_path / "summary.json"
    write_neighbor_rows(
        input_path,
        [
            neighbor_row(
                1,
                "The Chase",
                [
                    {"tmdb_id": 2, "original_title": "The Chaser", "display_title": "The Chaser", "script_bucket": "Latin", "exact_similarity": 0.85},
                    {"tmdb_id": 3, "original_title": "Chaser", "display_title": "Chaser", "script_bucket": "Latin", "exact_similarity": 0.42},
                ],
                popularity=31.5,
            ),
            neighbor_row(
                2,
                "The Chaser",
                [
                    {"tmdb_id": 1, "original_title": "The Chase", "display_title": "The Chase", "script_bucket": "Latin", "exact_similarity": 0.85},
                    {"tmdb_id": 3, "original_title": "Chaser", "display_title": "Chaser", "script_bucket": "Latin", "exact_similarity": 0.63},
                ],
            ),
            neighbor_row(
                3,
                "Chaser",
                [
                    {"tmdb_id": 2, "original_title": "The Chaser", "display_title": "The Chaser", "script_bucket": "Latin", "exact_similarity": 0.63}
                ],
            ),
        ],
    )

    summary = run_layout_stage(input_path=input_path, output_path=output_path, summary_path=summary_path, random_seed=42)

    rows = load_ndjson(output_path)
    assert [row["tmdb_id"] for row in rows] == [1, 2, 3]
    assert rows[0]["original_title"] == "The Chase"
    assert rows[0]["display_title"] == "The Chase"
    assert rows[0]["normalized_title"] == "thechase"
    assert rows[0]["normalized_compact_title"] == "thechase"
    assert rows[0]["script_bucket"] == "Latin"
    assert rows[0]["popularity"] == 31.5
    assert rows[0]["neighbor_count"] == 2
    assert isinstance(rows[0]["x"], float)
    assert isinstance(rows[0]["y"], float)
    assert summary["written_records"] == 3
    assert summary["random_seed"] == 42
    assert summary["algorithm"] == "hashed-neighborhood-projection"


def test_run_layout_stage_is_deterministic_for_fixed_inputs(tmp_path: Path) -> None:
    input_path = tmp_path / "neighbors.ndjson"
    output_a = tmp_path / "layout-a.ndjson"
    output_b = tmp_path / "layout-b.ndjson"
    summary_a = tmp_path / "summary-a.json"
    summary_b = tmp_path / "summary-b.json"
    write_neighbor_rows(
        input_path,
        [
            neighbor_row(
                1,
                "Dracula",
                [{"tmdb_id": 2, "original_title": "Dracul", "display_title": "Dracul", "script_bucket": "Latin", "exact_similarity": 0.8}],
            ),
            neighbor_row(
                2,
                "Dracul",
                [{"tmdb_id": 1, "original_title": "Dracula", "display_title": "Dracula", "script_bucket": "Latin", "exact_similarity": 0.8}],
            ),
        ],
    )

    run_layout_stage(input_path=input_path, output_path=output_a, summary_path=summary_a, random_seed=7)
    run_layout_stage(input_path=input_path, output_path=output_b, summary_path=summary_b, random_seed=7)

    assert output_a.read_text(encoding="utf-8") == output_b.read_text(encoding="utf-8")
    summary_a_data = json.loads(summary_a.read_text(encoding="utf-8"))
    summary_b_data = json.loads(summary_b.read_text(encoding="utf-8"))
    assert summary_a_data["algorithm"] == summary_b_data["algorithm"] == "hashed-neighborhood-projection"
    assert summary_a_data["processed_records"] == summary_b_data["processed_records"] == 2
    assert summary_a_data["written_records"] == summary_b_data["written_records"] == 2
    assert summary_a_data["random_seed"] == summary_b_data["random_seed"] == 7
    assert summary_a_data["n_neighbors"] == summary_b_data["n_neighbors"] == 1


def test_run_layout_stage_handles_single_record(tmp_path: Path) -> None:
    input_path = tmp_path / "neighbors.ndjson"
    output_path = tmp_path / "layout.ndjson"
    summary_path = tmp_path / "summary.json"
    write_neighbor_rows(
        input_path,
        [
            neighbor_row(
                1,
                "Ariel",
                [],
            )
        ],
    )

    summary = run_layout_stage(input_path=input_path, output_path=output_path, summary_path=summary_path, random_seed=42)

    rows = load_ndjson(output_path)
    assert rows == [
        {
            "display_title": "Ariel",
            "neighbor_count": 0,
            "normalized_compact_title": "ariel",
            "normalized_title": "ariel",
            "original_title": "Ariel",
            "popularity": 0.0,
            "script_bucket": "Latin",
            "tmdb_id": 1,
            "x": rows[0]["x"],
            "y": rows[0]["y"],
        }
    ]
    assert isinstance(rows[0]["x"], float)
    assert isinstance(rows[0]["y"], float)
    assert summary["written_records"] == 1
