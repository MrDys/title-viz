import json
from pathlib import Path

import pytest

from clustering import run_clustering_stage


def write_ndjson(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_ndjson(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def make_layout_row(tmdb_id: int, title: str, neighbor_count: int = 2, x: float = 0.0, y: float = 0.0) -> dict:
    normalized_title = title.lower().replace(":", " ").replace("/", " ")
    normalized_title = " ".join(normalized_title.split())
    normalized_compact_title = "".join(character for character in normalized_title if character.isalnum())
    return {
        "tmdb_id": tmdb_id,
        "original_title": title,
        "display_title": title,
        "normalized_title": normalized_title,
        "normalized_compact_title": normalized_compact_title,
        "script_bucket": "Latin",
        "neighbor_count": neighbor_count,
        "x": x,
        "y": y,
    }


def make_neighbor_row(tmdb_id: int, title: str, neighbors: list[tuple[int, str, float]]) -> dict:
    normalized_title = title.lower().replace(":", " ").replace("/", " ")
    normalized_title = " ".join(normalized_title.split())
    normalized_compact_title = "".join(character for character in normalized_title if character.isalnum())
    return {
        "tmdb_id": tmdb_id,
        "original_title": title,
        "display_title": title,
        "normalized_compact_title": normalized_compact_title,
        "script_bucket": "Latin",
        "similarity_semantics": "title-text-resemblance",
        "top_k": max(4, len(neighbors) + 1),
        "similarity_floor": 0.2,
        "neighbors": [
            {
                "tmdb_id": neighbor_id,
                "display_title": neighbor_title,
                "original_title": neighbor_title,
                "normalized_compact_title": "".join(
                    character
                    for character in " ".join(neighbor_title.lower().replace(":", " ").replace("/", " ").split())
                    if character.isalnum()
                ),
                "script_bucket": "Latin",
                "exact_similarity": similarity,
            }
            for neighbor_id, neighbor_title, similarity in neighbors
        ],
    }


def run_case(tmp_path: Path, titles: list[str], neighbor_map: dict[int, list[tuple[int, str, float]]]) -> list[dict]:
    layout_path = tmp_path / "layout.ndjson"
    neighbors_path = tmp_path / "neighbors.ndjson"
    output_path = tmp_path / "constellations.ndjson"
    summary_path = tmp_path / "summary.json"

    write_ndjson(
        layout_path,
        [
            make_layout_row(tmdb_id=index + 1, title=title, neighbor_count=len(neighbor_map.get(index + 1, [])), x=index * 0.1, y=0.0)
            for index, title in enumerate(titles)
        ],
    )
    write_ndjson(
        neighbors_path,
        [make_neighbor_row(tmdb_id=index + 1, title=title, neighbors=neighbor_map.get(index + 1, [])) for index, title in enumerate(titles)],
    )

    run_clustering_stage(
        layout_input_path=layout_path,
        neighbor_input_path=neighbors_path,
        output_path=output_path,
        summary_path=summary_path,
        overview_similarity_floor=0.55,
        max_nodes_per_constellation=10,
        mutual_only=False,
    )
    return load_ndjson(output_path)


def test_run_clustering_stage_groups_mutual_neighbors_into_constellations(tmp_path: Path) -> None:
    layout_path = tmp_path / "layout.ndjson"
    neighbors_path = tmp_path / "neighbors.ndjson"
    output_path = tmp_path / "constellations.ndjson"
    summary_path = tmp_path / "summary.json"

    write_ndjson(
        layout_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "Dracula",
                "display_title": "Dracula",
                "normalized_title": "dracula",
                "normalized_compact_title": "dracula",
                "script_bucket": "Latin",
                "neighbor_count": 1,
                "x": 0.0,
                "y": 0.0,
            },
            {
                "tmdb_id": 2,
                "original_title": "Dracul",
                "display_title": "Dracul",
                "normalized_title": "dracul",
                "normalized_compact_title": "dracul",
                "script_bucket": "Latin",
                "neighbor_count": 1,
                "x": 0.1,
                "y": 0.05,
            },
            {
                "tmdb_id": 3,
                "original_title": "Face/Off",
                "display_title": "Face/Off",
                "normalized_title": "face off",
                "normalized_compact_title": "faceoff",
                "script_bucket": "Latin",
                "neighbor_count": 1,
                "x": 2.0,
                "y": 2.0,
            },
            {
                "tmdb_id": 4,
                "original_title": "Face Off",
                "display_title": "Face Off",
                "normalized_title": "face off",
                "normalized_compact_title": "faceoff",
                "script_bucket": "Latin",
                "neighbor_count": 1,
                "x": 2.1,
                "y": 2.05,
            },
        ],
    )
    write_ndjson(
        neighbors_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "Dracula",
                "display_title": "Dracula",
                "normalized_compact_title": "dracula",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [{"tmdb_id": 2, "display_title": "Dracul", "original_title": "Dracul", "normalized_compact_title": "dracul", "script_bucket": "Latin", "exact_similarity": 0.9}],
            },
            {
                "tmdb_id": 2,
                "original_title": "Dracul",
                "display_title": "Dracul",
                "normalized_compact_title": "dracul",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [{"tmdb_id": 1, "display_title": "Dracula", "original_title": "Dracula", "normalized_compact_title": "dracula", "script_bucket": "Latin", "exact_similarity": 0.9}],
            },
            {
                "tmdb_id": 3,
                "original_title": "Face/Off",
                "display_title": "Face/Off",
                "normalized_compact_title": "faceoff",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [{"tmdb_id": 4, "display_title": "Face Off", "original_title": "Face Off", "normalized_compact_title": "faceoff", "script_bucket": "Latin", "exact_similarity": 1.0}],
            },
            {
                "tmdb_id": 4,
                "original_title": "Face Off",
                "display_title": "Face Off",
                "normalized_compact_title": "faceoff",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [{"tmdb_id": 3, "display_title": "Face/Off", "original_title": "Face/Off", "normalized_compact_title": "faceoff", "script_bucket": "Latin", "exact_similarity": 1.0}],
            },
        ],
    )

    summary = run_clustering_stage(
        layout_input_path=layout_path,
        neighbor_input_path=neighbors_path,
        output_path=output_path,
        summary_path=summary_path,
        overview_similarity_floor=0.55,
        max_nodes_per_constellation=10,
    )

    rows = load_ndjson(output_path)
    cluster_by_tmdb_id = {row["tmdb_id"]: row["cluster_id"] for row in rows}
    assert cluster_by_tmdb_id[1] == cluster_by_tmdb_id[2]
    assert cluster_by_tmdb_id[3] == cluster_by_tmdb_id[4]
    assert cluster_by_tmdb_id[1] != cluster_by_tmdb_id[3]
    assert rows[0]["cluster_label"] == "Dracula"
    assert summary["constellation_count"] == 2
    assert summary["algorithm"] == "mutual-neighbor-components"


def test_run_clustering_stage_is_deterministic(tmp_path: Path) -> None:
    layout_path = tmp_path / "layout.ndjson"
    neighbors_path = tmp_path / "neighbors.ndjson"
    output_a = tmp_path / "a.ndjson"
    output_b = tmp_path / "b.ndjson"
    summary_a = tmp_path / "a.json"
    summary_b = tmp_path / "b.json"

    write_ndjson(
        layout_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "One For The Road",
                "display_title": "One For The Road",
                "normalized_title": "one for the road",
                "normalized_compact_title": "onefortheroad",
                "script_bucket": "Latin",
                "neighbor_count": 0,
                "x": 0.0,
                "y": 0.0,
            }
        ],
    )
    write_ndjson(
        neighbors_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "One For The Road",
                "display_title": "One For The Road",
                "normalized_compact_title": "onefortheroad",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [],
            }
        ],
    )

    run_clustering_stage(layout_input_path=layout_path, neighbor_input_path=neighbors_path, output_path=output_a, summary_path=summary_a)
    run_clustering_stage(layout_input_path=layout_path, neighbor_input_path=neighbors_path, output_path=output_b, summary_path=summary_b)

    assert output_a.read_text(encoding="utf-8") == output_b.read_text(encoding="utf-8")
    summary_a_data = json.loads(summary_a.read_text(encoding="utf-8"))
    summary_b_data = json.loads(summary_b.read_text(encoding="utf-8"))
    assert summary_a_data["algorithm"] == summary_b_data["algorithm"] == "mutual-neighbor-components"
    assert summary_a_data["constellation_count"] == summary_b_data["constellation_count"] == 1
    assert summary_a_data["overview_similarity_floor"] == summary_b_data["overview_similarity_floor"] == 0.55
    assert summary_a_data["written_records"] == summary_b_data["written_records"] == 1


def test_run_clustering_stage_prefers_literal_shared_phrases_for_labels(tmp_path: Path) -> None:
    layout_path = tmp_path / "layout.ndjson"
    neighbors_path = tmp_path / "neighbors.ndjson"
    output_path = tmp_path / "constellations.ndjson"
    summary_path = tmp_path / "summary.json"

    write_ndjson(
        layout_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "The Evil Dead",
                "display_title": "The Evil Dead",
                "normalized_title": "the evil dead",
                "normalized_compact_title": "theevildead",
                "script_bucket": "Latin",
                "neighbor_count": 2,
                "x": 0.0,
                "y": 0.0,
            },
            {
                "tmdb_id": 2,
                "original_title": "Evil Dead II",
                "display_title": "Evil Dead II",
                "normalized_title": "evil dead ii",
                "normalized_compact_title": "evildeadii",
                "script_bucket": "Latin",
                "neighbor_count": 2,
                "x": 0.1,
                "y": 0.0,
            },
            {
                "tmdb_id": 3,
                "original_title": "My Name Is Evil",
                "display_title": "My Name Is Evil",
                "normalized_title": "my name is evil",
                "normalized_compact_title": "mynameisevil",
                "script_bucket": "Latin",
                "neighbor_count": 1,
                "x": 0.2,
                "y": 0.0,
            },
        ],
    )
    write_ndjson(
        neighbors_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "The Evil Dead",
                "display_title": "The Evil Dead",
                "normalized_compact_title": "theevildead",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 2, "display_title": "Evil Dead II", "original_title": "Evil Dead II", "normalized_compact_title": "evildeadii", "script_bucket": "Latin", "exact_similarity": 0.8},
                    {"tmdb_id": 3, "display_title": "My Name Is Evil", "original_title": "My Name Is Evil", "normalized_compact_title": "mynameisevil", "script_bucket": "Latin", "exact_similarity": 0.6},
                ],
            },
            {
                "tmdb_id": 2,
                "original_title": "Evil Dead II",
                "display_title": "Evil Dead II",
                "normalized_compact_title": "evildeadii",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 1, "display_title": "The Evil Dead", "original_title": "The Evil Dead", "normalized_compact_title": "theevildead", "script_bucket": "Latin", "exact_similarity": 0.8},
                ],
            },
            {
                "tmdb_id": 3,
                "original_title": "My Name Is Evil",
                "display_title": "My Name Is Evil",
                "normalized_compact_title": "mynameisevil",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 1, "display_title": "The Evil Dead", "original_title": "The Evil Dead", "normalized_compact_title": "theevildead", "script_bucket": "Latin", "exact_similarity": 0.6},
                ],
            },
        ],
    )

    run_clustering_stage(
        layout_input_path=layout_path,
        neighbor_input_path=neighbors_path,
        output_path=output_path,
        summary_path=summary_path,
        overview_similarity_floor=0.55,
        max_nodes_per_constellation=10,
        mutual_only=False,
    )

    rows = load_ndjson(output_path)
    assert rows[0]["cluster_label"] == "Evil Dead"


def test_run_clustering_stage_falls_back_to_representative_title_when_phrase_is_weak(tmp_path: Path) -> None:
    layout_path = tmp_path / "layout.ndjson"
    neighbors_path = tmp_path / "neighbors.ndjson"
    output_path = tmp_path / "constellations.ndjson"
    summary_path = tmp_path / "summary.json"

    write_ndjson(
        layout_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "Groundhog Day",
                "display_title": "Groundhog Day",
                "normalized_title": "groundhog day",
                "normalized_compact_title": "groundhogday",
                "script_bucket": "Latin",
                "neighbor_count": 3,
                "x": 0.0,
                "y": 0.0,
            },
            {
                "tmdb_id": 2,
                "original_title": "North by Northwest",
                "display_title": "North by Northwest",
                "normalized_title": "north by northwest",
                "normalized_compact_title": "northbynorthwest",
                "script_bucket": "Latin",
                "neighbor_count": 2,
                "x": 0.1,
                "y": 0.0,
            },
            {
                "tmdb_id": 3,
                "original_title": "Fight Club",
                "display_title": "Fight Club",
                "normalized_title": "fight club",
                "normalized_compact_title": "fightclub",
                "script_bucket": "Latin",
                "neighbor_count": 1,
                "x": 0.2,
                "y": 0.0,
            },
        ],
    )
    write_ndjson(
        neighbors_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "Groundhog Day",
                "display_title": "Groundhog Day",
                "normalized_compact_title": "groundhogday",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [{"tmdb_id": 2, "display_title": "North by Northwest", "original_title": "North by Northwest", "normalized_compact_title": "northbynorthwest", "script_bucket": "Latin", "exact_similarity": 0.6}],
            },
            {
                "tmdb_id": 2,
                "original_title": "North by Northwest",
                "display_title": "North by Northwest",
                "normalized_compact_title": "northbynorthwest",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 1, "display_title": "Groundhog Day", "original_title": "Groundhog Day", "normalized_compact_title": "groundhogday", "script_bucket": "Latin", "exact_similarity": 0.6},
                    {"tmdb_id": 3, "display_title": "Fight Club", "original_title": "Fight Club", "normalized_compact_title": "fightclub", "script_bucket": "Latin", "exact_similarity": 0.58},
                ],
            },
            {
                "tmdb_id": 3,
                "original_title": "Fight Club",
                "display_title": "Fight Club",
                "normalized_compact_title": "fightclub",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 4,
                "similarity_floor": 0.2,
                "neighbors": [{"tmdb_id": 2, "display_title": "North by Northwest", "original_title": "North by Northwest", "normalized_compact_title": "northbynorthwest", "script_bucket": "Latin", "exact_similarity": 0.58}],
            },
        ],
    )

    run_clustering_stage(
        layout_input_path=layout_path,
        neighbor_input_path=neighbors_path,
        output_path=output_path,
        summary_path=summary_path,
        overview_similarity_floor=0.55,
        max_nodes_per_constellation=10,
    )

    rows = load_ndjson(output_path)
    assert rows[0]["cluster_label"] in {"Groundhog Day", "North by Northwest", "Fight Club"}


def test_run_clustering_stage_prunes_titles_that_do_not_match_shared_phrase(tmp_path: Path) -> None:
    layout_path = tmp_path / "layout.ndjson"
    neighbors_path = tmp_path / "neighbors.ndjson"
    output_path = tmp_path / "constellations.ndjson"
    summary_path = tmp_path / "summary.json"

    write_ndjson(
        layout_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "On the Waterfront",
                "display_title": "On the Waterfront",
                "normalized_title": "on the waterfront",
                "normalized_compact_title": "onthewaterfront",
                "script_bucket": "Latin",
                "neighbor_count": 2,
                "x": 0.0,
                "y": 0.0,
            },
            {
                "tmdb_id": 2,
                "original_title": "It's in the Water",
                "display_title": "It's in the Water",
                "normalized_title": "it's in the water",
                "normalized_compact_title": "itsinthewater",
                "script_bucket": "Latin",
                "neighbor_count": 2,
                "x": 0.1,
                "y": 0.0,
            },
            {
                "tmdb_id": 3,
                "original_title": "The Water Babies",
                "display_title": "The Water Babies",
                "normalized_title": "the water babies",
                "normalized_compact_title": "thewaterbabies",
                "script_bucket": "Latin",
                "neighbor_count": 2,
                "x": 0.2,
                "y": 0.0,
            },
            {
                "tmdb_id": 4,
                "original_title": "Sheena",
                "display_title": "Sheena",
                "normalized_title": "sheena",
                "normalized_compact_title": "sheena",
                "script_bucket": "Latin",
                "neighbor_count": 1,
                "x": 0.3,
                "y": 0.0,
            },
            {
                "tmdb_id": 5,
                "original_title": "I Cover the Waterfront",
                "display_title": "I Cover the Waterfront",
                "normalized_title": "i cover the waterfront",
                "normalized_compact_title": "icoverthewaterfront",
                "script_bucket": "Latin",
                "neighbor_count": 1,
                "x": 0.4,
                "y": 0.0,
            },
        ],
    )
    write_ndjson(
        neighbors_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "On the Waterfront",
                "display_title": "On the Waterfront",
                "normalized_compact_title": "onthewaterfront",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 5,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 2, "display_title": "It's in the Water", "original_title": "It's in the Water", "normalized_compact_title": "itsinthewater", "script_bucket": "Latin", "exact_similarity": 0.75},
                    {"tmdb_id": 5, "display_title": "I Cover the Waterfront", "original_title": "I Cover the Waterfront", "normalized_compact_title": "icoverthewaterfront", "script_bucket": "Latin", "exact_similarity": 0.84},
                ],
            },
            {
                "tmdb_id": 2,
                "original_title": "It's in the Water",
                "display_title": "It's in the Water",
                "normalized_compact_title": "itsinthewater",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 5,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 1, "display_title": "On the Waterfront", "original_title": "On the Waterfront", "normalized_compact_title": "onthewaterfront", "script_bucket": "Latin", "exact_similarity": 0.75},
                    {"tmdb_id": 3, "display_title": "The Water Babies", "original_title": "The Water Babies", "normalized_compact_title": "thewaterbabies", "script_bucket": "Latin", "exact_similarity": 0.8},
                ],
            },
            {
                "tmdb_id": 3,
                "original_title": "The Water Babies",
                "display_title": "The Water Babies",
                "normalized_compact_title": "thewaterbabies",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 5,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 2, "display_title": "It's in the Water", "original_title": "It's in the Water", "normalized_compact_title": "itsinthewater", "script_bucket": "Latin", "exact_similarity": 0.8},
                    {"tmdb_id": 4, "display_title": "Sheena", "original_title": "Sheena", "normalized_compact_title": "sheena", "script_bucket": "Latin", "exact_similarity": 0.58},
                ],
            },
            {
                "tmdb_id": 4,
                "original_title": "Sheena",
                "display_title": "Sheena",
                "normalized_compact_title": "sheena",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 5,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 3, "display_title": "The Water Babies", "original_title": "The Water Babies", "normalized_compact_title": "thewaterbabies", "script_bucket": "Latin", "exact_similarity": 0.58},
                ],
            },
            {
                "tmdb_id": 5,
                "original_title": "I Cover the Waterfront",
                "display_title": "I Cover the Waterfront",
                "normalized_compact_title": "icoverthewaterfront",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 5,
                "similarity_floor": 0.2,
                "neighbors": [
                    {"tmdb_id": 1, "display_title": "On the Waterfront", "original_title": "On the Waterfront", "normalized_compact_title": "onthewaterfront", "script_bucket": "Latin", "exact_similarity": 0.84},
                ],
            },
        ],
    )

    run_clustering_stage(
        layout_input_path=layout_path,
        neighbor_input_path=neighbors_path,
        output_path=output_path,
        summary_path=summary_path,
        overview_similarity_floor=0.55,
        max_nodes_per_constellation=10,
    )

    rows = load_ndjson(output_path)
    cluster_by_tmdb_id = {row["tmdb_id"]: row["cluster_id"] for row in rows}
    assert cluster_by_tmdb_id[1] == cluster_by_tmdb_id[2] == cluster_by_tmdb_id[3] == cluster_by_tmdb_id[5]
    assert cluster_by_tmdb_id[4] != cluster_by_tmdb_id[3]


def test_run_clustering_stage_prunes_low_support_fringe_from_broad_unigram_cluster(tmp_path: Path) -> None:
    layout_path = tmp_path / "layout.ndjson"
    neighbors_path = tmp_path / "neighbors.ndjson"
    output_path = tmp_path / "constellations.ndjson"
    summary_path = tmp_path / "summary.json"

    write_ndjson(
        layout_path,
        [
            {"tmdb_id": 1, "original_title": "Jingle All the Way", "display_title": "Jingle All the Way", "normalized_title": "jingle all the way", "normalized_compact_title": "jinglealltheway", "script_bucket": "Latin", "neighbor_count": 3, "x": 0.0, "y": 0.0},
            {"tmdb_id": 2, "original_title": "Far and Away", "display_title": "Far and Away", "normalized_title": "far and away", "normalized_compact_title": "farandaway", "script_bucket": "Latin", "neighbor_count": 3, "x": 0.1, "y": 0.0},
            {"tmdb_id": 3, "original_title": "Fly Away Home", "display_title": "Fly Away Home", "normalized_title": "fly away home", "normalized_compact_title": "flyawayhome", "script_bucket": "Latin", "neighbor_count": 2, "x": 0.2, "y": 0.0},
            {"tmdb_id": 4, "original_title": "Away from Her", "display_title": "Away from Her", "normalized_title": "away from her", "normalized_compact_title": "awayfromher", "script_bucket": "Latin", "neighbor_count": 2, "x": 0.3, "y": 0.0},
            {"tmdb_id": 5, "original_title": "Getting Hurt", "display_title": "Getting Hurt", "normalized_title": "getting hurt", "normalized_compact_title": "gettinghurt", "script_bucket": "Latin", "neighbor_count": 1, "x": 0.4, "y": 0.0},
        ],
    )
    write_ndjson(
        neighbors_path,
        [
            {"tmdb_id": 1, "original_title": "Jingle All the Way", "display_title": "Jingle All the Way", "normalized_compact_title": "jinglealltheway", "script_bucket": "Latin", "similarity_semantics": "title-text-resemblance", "top_k": 5, "similarity_floor": 0.2, "neighbors": [
                {"tmdb_id": 2, "display_title": "Far and Away", "original_title": "Far and Away", "normalized_compact_title": "farandaway", "script_bucket": "Latin", "exact_similarity": 0.71},
                {"tmdb_id": 4, "display_title": "Away from Her", "original_title": "Away from Her", "normalized_compact_title": "awayfromher", "script_bucket": "Latin", "exact_similarity": 0.67},
            ]},
            {"tmdb_id": 2, "original_title": "Far and Away", "display_title": "Far and Away", "normalized_compact_title": "farandaway", "script_bucket": "Latin", "similarity_semantics": "title-text-resemblance", "top_k": 5, "similarity_floor": 0.2, "neighbors": [
                {"tmdb_id": 1, "display_title": "Jingle All the Way", "original_title": "Jingle All the Way", "normalized_compact_title": "jinglealltheway", "script_bucket": "Latin", "exact_similarity": 0.71},
                {"tmdb_id": 3, "display_title": "Fly Away Home", "original_title": "Fly Away Home", "normalized_compact_title": "flyawayhome", "script_bucket": "Latin", "exact_similarity": 0.74},
                {"tmdb_id": 4, "display_title": "Away from Her", "original_title": "Away from Her", "normalized_compact_title": "awayfromher", "script_bucket": "Latin", "exact_similarity": 0.69},
            ]},
            {"tmdb_id": 3, "original_title": "Fly Away Home", "display_title": "Fly Away Home", "normalized_compact_title": "flyawayhome", "script_bucket": "Latin", "similarity_semantics": "title-text-resemblance", "top_k": 5, "similarity_floor": 0.2, "neighbors": [
                {"tmdb_id": 2, "display_title": "Far and Away", "original_title": "Far and Away", "normalized_compact_title": "farandaway", "script_bucket": "Latin", "exact_similarity": 0.74},
                {"tmdb_id": 5, "display_title": "Getting Hurt", "original_title": "Getting Hurt", "normalized_compact_title": "gettinghurt", "script_bucket": "Latin", "exact_similarity": 0.57},
            ]},
            {"tmdb_id": 4, "original_title": "Away from Her", "display_title": "Away from Her", "normalized_compact_title": "awayfromher", "script_bucket": "Latin", "similarity_semantics": "title-text-resemblance", "top_k": 5, "similarity_floor": 0.2, "neighbors": [
                {"tmdb_id": 1, "display_title": "Jingle All the Way", "original_title": "Jingle All the Way", "normalized_compact_title": "jinglealltheway", "script_bucket": "Latin", "exact_similarity": 0.67},
                {"tmdb_id": 2, "display_title": "Far and Away", "original_title": "Far and Away", "normalized_compact_title": "farandaway", "script_bucket": "Latin", "exact_similarity": 0.69},
            ]},
            {"tmdb_id": 5, "original_title": "Getting Hurt", "display_title": "Getting Hurt", "normalized_compact_title": "gettinghurt", "script_bucket": "Latin", "similarity_semantics": "title-text-resemblance", "top_k": 5, "similarity_floor": 0.2, "neighbors": [
                {"tmdb_id": 3, "display_title": "Fly Away Home", "original_title": "Fly Away Home", "normalized_compact_title": "flyawayhome", "script_bucket": "Latin", "exact_similarity": 0.57},
            ]},
        ],
    )

    run_clustering_stage(
        layout_input_path=layout_path,
        neighbor_input_path=neighbors_path,
        output_path=output_path,
        summary_path=summary_path,
        overview_similarity_floor=0.55,
        max_nodes_per_constellation=10,
    )

    rows = load_ndjson(output_path)
    cluster_by_tmdb_id = {row["tmdb_id"]: row["cluster_id"] for row in rows}
    assert cluster_by_tmdb_id[2] == cluster_by_tmdb_id[3] == cluster_by_tmdb_id[4]
    assert cluster_by_tmdb_id[1] != cluster_by_tmdb_id[2]
    assert cluster_by_tmdb_id[5] != cluster_by_tmdb_id[3]


def test_run_clustering_stage_keeps_impossible_title_family_together(tmp_path: Path) -> None:
    titles = [
        "Mission: Impossible",
        "Mission: Impossible II",
        "Mission: Impossible III",
        "Done the Impossible",
        "The Impossible Years",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.95), (3, titles[2], 0.93), (4, titles[3], 0.77), (5, titles[4], 0.74)],
            2: [(1, titles[0], 0.95), (3, titles[2], 0.95), (4, titles[3], 0.76)],
            3: [(1, titles[0], 0.93), (2, titles[1], 0.95), (5, titles[4], 0.74)],
            4: [(1, titles[0], 0.77), (2, titles[1], 0.76), (5, titles[4], 0.7)],
            5: [(1, titles[0], 0.74), (3, titles[2], 0.74), (4, titles[3], 0.7)],
        },
    )

    cluster_by_title = {row["display_title"]: row["cluster_id"] for row in rows}
    assert len({cluster_by_title[title] for title in titles}) == 1


def test_run_clustering_stage_prunes_non_impossible_intrusions(tmp_path: Path) -> None:
    titles = [
        "Mission: Impossible",
        "Impossible Dream",
        "Beyond Impossible",
        "Attenborough the Controller",
        "REMOTE VIEWING",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.8), (3, titles[2], 0.75), (4, titles[3], 0.58)],
            2: [(1, titles[0], 0.8), (3, titles[2], 0.74), (5, titles[4], 0.57)],
            3: [(1, titles[0], 0.75), (2, titles[1], 0.74)],
            4: [(1, titles[0], 0.58)],
            5: [(2, titles[1], 0.57)],
        },
    )

    cluster_by_title = {row["display_title"]: row["cluster_id"] for row in rows}
    assert cluster_by_title["Mission: Impossible"] == cluster_by_title["Impossible Dream"]
    assert cluster_by_title["Attenborough the Controller"] != cluster_by_title["Mission: Impossible"]
    assert cluster_by_title["REMOTE VIEWING"] != cluster_by_title["Mission: Impossible"]


def test_run_clustering_stage_disambiguates_duplicate_unigram_labels(tmp_path: Path) -> None:
    titles = [
        "Black Christmas",
        "Christmas Evil",
        "Office Christmas Party",
        "A Christmas Story",
        "Last Christmas",
        "Christmas Vacation",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.74), (3, titles[2], 0.7)],
            2: [(1, titles[0], 0.74), (3, titles[2], 0.69)],
            3: [(1, titles[0], 0.7), (2, titles[1], 0.69)],
            4: [(5, titles[4], 0.75), (6, titles[5], 0.73)],
            5: [(4, titles[3], 0.75), (6, titles[5], 0.7)],
            6: [(4, titles[3], 0.73), (5, titles[4], 0.7)],
        },
    )

    cluster_ids = {row["cluster_id"] for row in rows}
    labels = {row["cluster_label"] for row in rows}
    assert len(cluster_ids) == 1
    assert labels == {"Christmas"}


def test_run_clustering_stage_keeps_unigram_label_when_bigram_is_weak(tmp_path: Path) -> None:
    titles = [
        "Secret",
        "Secret Agent",
        "Secret Garden",
        "Secret of Success",
        "Secret World",
        "Secret Window",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.78), (3, titles[2], 0.76), (4, titles[3], 0.74)],
            2: [(1, titles[0], 0.78), (3, titles[2], 0.72), (5, titles[4], 0.68)],
            3: [(1, titles[0], 0.76), (2, titles[1], 0.72), (6, titles[5], 0.67)],
            4: [(1, titles[0], 0.74), (5, titles[4], 0.69)],
            5: [(2, titles[1], 0.68), (4, titles[3], 0.69), (6, titles[5], 0.7)],
            6: [(3, titles[2], 0.67), (5, titles[4], 0.7)],
        },
    )

    labels = {row["cluster_id"]: row["cluster_label"] for row in rows}
    assert set(labels.values()) == {"Secret"}


def test_run_clustering_stage_prefers_strong_multiword_field_label(tmp_path: Path) -> None:
    titles = [
        "National Theatre Live: Hamlet",
        "National Theatre Live: Medea",
        "National Theatre Live: The Threepenny Opera",
        "National Theatre Live: Frankenstein",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.87), (3, titles[2], 0.84), (4, titles[3], 0.83)],
            2: [(1, titles[0], 0.87), (3, titles[2], 0.82), (4, titles[3], 0.81)],
            3: [(1, titles[0], 0.84), (2, titles[1], 0.82), (4, titles[3], 0.8)],
            4: [(1, titles[0], 0.83), (2, titles[1], 0.81), (3, titles[2], 0.8)],
        },
    )

    labels = {row["cluster_label"] for row in rows}
    assert labels == {"National Theatre Live"}


def test_run_clustering_stage_does_not_promote_weak_dark_phrase_over_dark_field(tmp_path: Path) -> None:
    titles = [
        "Dark Star",
        "Dark City",
        "Dark Water",
        "Welcome to the Darkness",
        "After Dark",
        "Darkness Falls",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.78), (3, titles[2], 0.76), (4, titles[3], 0.69)],
            2: [(1, titles[0], 0.78), (3, titles[2], 0.75), (5, titles[4], 0.67)],
            3: [(1, titles[0], 0.76), (2, titles[1], 0.75), (6, titles[5], 0.68)],
            4: [(1, titles[0], 0.69), (5, titles[4], 0.66)],
            5: [(2, titles[1], 0.67), (4, titles[3], 0.66), (6, titles[5], 0.65)],
            6: [(3, titles[2], 0.68), (5, titles[4], 0.65)],
        },
    )

    labels = {row["cluster_label"] for row in rows}
    assert labels == {"Dark"}


def test_run_clustering_stage_does_not_promote_weak_devil_phrase_over_devil_field(tmp_path: Path) -> None:
    titles = [
        "The Devil",
        "Devil's Due",
        "The Devil's Chair",
        "Eye of the Devil",
        "Devil in a Blue Dress",
        "Daredevil",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.79), (3, titles[2], 0.77), (4, titles[3], 0.75)],
            2: [(1, titles[0], 0.79), (3, titles[2], 0.78), (5, titles[4], 0.72)],
            3: [(1, titles[0], 0.77), (2, titles[1], 0.78), (4, titles[3], 0.73), (6, titles[5], 0.67)],
            4: [(1, titles[0], 0.75), (3, titles[2], 0.73), (5, titles[4], 0.71)],
            5: [(2, titles[1], 0.72), (4, titles[3], 0.71), (6, titles[5], 0.66)],
            6: [(3, titles[2], 0.67), (5, titles[4], 0.66)],
        },
    )

    devil_cluster_id = next(row["cluster_id"] for row in rows if row["display_title"] == "The Devil")
    devil_cluster_labels = {row["cluster_label"] for row in rows if row["cluster_id"] == devil_cluster_id}
    assert devil_cluster_labels == {"Devil"}


def test_run_clustering_stage_does_not_treat_mother_and_brother_as_other_titles(tmp_path: Path) -> None:
    titles = [
        "Other",
        "Other Side",
        "Mother",
        "Brother",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.9), (3, titles[2], 0.59)],
            2: [(1, titles[0], 0.9), (4, titles[3], 0.58)],
            3: [(1, titles[0], 0.59)],
            4: [(2, titles[1], 0.58)],
        },
    )

    cluster_by_title = {row["display_title"]: row["cluster_id"] for row in rows}
    assert cluster_by_title["Other"] == cluster_by_title["Other Side"]
    assert cluster_by_title["Mother"] != cluster_by_title["Other"]
    assert cluster_by_title["Brother"] != cluster_by_title["Other"]


def test_run_clustering_stage_prefers_walking_family_over_living_dead_chain(tmp_path: Path) -> None:
    titles = [
        "Walking Man",
        "Walking Out",
        "Walking the Dog",
        "I Am Walker",
        "Night of the Living Dead",
        "Flight of the Living Dead",
        "Sleeping with the Enemy",
        "Skinwalkers",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.81), (3, titles[2], 0.8), (4, titles[3], 0.78), (8, titles[7], 0.59)],
            2: [(1, titles[0], 0.81), (3, titles[2], 0.79), (4, titles[3], 0.76)],
            3: [(1, titles[0], 0.8), (2, titles[1], 0.79), (4, titles[3], 0.74)],
            4: [(1, titles[0], 0.78), (2, titles[1], 0.76), (3, titles[2], 0.74)],
            5: [(6, titles[5], 0.84), (7, titles[6], 0.61)],
            6: [(5, titles[4], 0.84)],
            7: [(5, titles[4], 0.61)],
            8: [(1, titles[0], 0.59)],
        },
    )

    cluster_by_title = {row["display_title"]: row["cluster_id"] for row in rows}
    assert cluster_by_title["Walking Man"] == cluster_by_title["Walking Out"] == cluster_by_title["Walking the Dog"]
    assert cluster_by_title["Walking Man"] != cluster_by_title["Night of the Living Dead"]
    assert cluster_by_title["Walking Man"] != cluster_by_title["Skinwalkers"]


def test_run_clustering_stage_prunes_day_after_intrusions_from_yesterday_family(tmp_path: Path) -> None:
    titles = [
        "Yesterday",
        "Yesterdays",
        "Only Yesterday",
        "Yesterday Island",
        "Donbass. Yesterday, Today and Tomorrow",
        "The Day After",
        "The Day After Peace",
        "Heat After Dark",
        "Better Off Dead...",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.88), (3, titles[2], 0.85), (4, titles[3], 0.83), (5, titles[4], 0.82), (6, titles[5], 0.59)],
            2: [(1, titles[0], 0.88), (3, titles[2], 0.82), (5, titles[4], 0.8)],
            3: [(1, titles[0], 0.85), (2, titles[1], 0.82), (4, titles[3], 0.8)],
            4: [(1, titles[0], 0.83), (3, titles[2], 0.8), (5, titles[4], 0.79)],
            5: [(1, titles[0], 0.82), (2, titles[1], 0.8), (4, titles[3], 0.79), (6, titles[5], 0.58)],
            6: [(1, titles[0], 0.59), (5, titles[4], 0.58), (7, titles[6], 0.86), (8, titles[7], 0.57)],
            7: [(6, titles[5], 0.86)],
            8: [(6, titles[5], 0.57), (9, titles[8], 0.56)],
            9: [(8, titles[7], 0.56)],
        },
    )

    cluster_by_title = {row["display_title"]: row["cluster_id"] for row in rows}
    assert cluster_by_title["Yesterday"] == cluster_by_title["Yesterdays"] == cluster_by_title["Only Yesterday"]
    assert cluster_by_title["The Day After"] != cluster_by_title["Yesterday"]
    assert cluster_by_title["Heat After Dark"] != cluster_by_title["Yesterday"]


def test_run_clustering_stage_prunes_near_and_cyborg_from_dear_family(tmp_path: Path) -> None:
    titles = [
        "Dear John",
        "Dear Me",
        "deardiary.wtf",
        "Near Death",
        "Cyborg",
        "Cyborg 2",
        "Husbands and Wives",
        "I'm Sorry",
        "John, I'm Sorry",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.82), (3, titles[2], 0.79), (9, titles[8], 0.58), (4, titles[3], 0.57)],
            2: [(1, titles[0], 0.82), (3, titles[2], 0.78), (8, titles[7], 0.56)],
            3: [(1, titles[0], 0.79), (2, titles[1], 0.78)],
            4: [(1, titles[0], 0.57), (5, titles[4], 0.56)],
            5: [(4, titles[3], 0.56), (6, titles[5], 0.92)],
            6: [(5, titles[4], 0.92)],
            7: [(8, titles[7], 0.55)],
            8: [(2, titles[1], 0.56), (7, titles[7 - 1], 0.55), (9, titles[8], 0.76)],
            9: [(1, titles[0], 0.58), (8, titles[7], 0.76)],
        },
    )

    cluster_by_title = {row["display_title"]: row["cluster_id"] for row in rows}
    assert cluster_by_title["Dear John"] == cluster_by_title["Dear Me"]
    assert cluster_by_title["Near Death"] != cluster_by_title["Dear John"]
    assert cluster_by_title["Cyborg"] != cluster_by_title["Dear John"]


def test_run_clustering_stage_rejects_bottom_as_broad_false_anchor(tmp_path: Path) -> None:
    titles = [
        "Bottom",
        "BMX Bandits",
        "Lady and the Tramp II: Scamp's Adventure",
        "Pride 26: Bad To The Bone",
        "The Boys in the Band",
    ]
    rows = run_case(
        tmp_path,
        titles,
        {
            1: [(2, titles[1], 0.57), (3, titles[2], 0.56)],
            2: [(1, titles[0], 0.57), (4, titles[3], 0.56)],
            3: [(1, titles[0], 0.56), (5, titles[4], 0.55)],
            4: [(2, titles[1], 0.56)],
            5: [(3, titles[2], 0.55)],
        },
    )

    cluster_by_title = {row["display_title"]: row["cluster_id"] for row in rows}
    assert cluster_by_title["Bottom"] != cluster_by_title["BMX Bandits"]
