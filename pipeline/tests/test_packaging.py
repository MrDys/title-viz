import json
from pathlib import Path

from packaging import package_exact_neighborhood, package_multiscale_map


def write_ndjson(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def test_package_exact_neighborhood_writes_sharded_payloads_and_manifest(tmp_path: Path) -> None:
    input_path = tmp_path / "neighbors.ndjson"
    output_dir = tmp_path / "exact-neighborhood"
    summary_path = tmp_path / "exact-summary.json"
    write_ndjson(
        input_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "The Chase",
                "display_title": "The Chase",
                "normalized_compact_title": "thechase",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 10,
                "similarity_floor": 0.2,
                "neighbors": [
                    {
                        "tmdb_id": 3,
                        "original_title": "The Chaser",
                        "display_title": "The Chaser",
                        "normalized_compact_title": "thechaser",
                        "script_bucket": "Latin",
                        "exact_similarity": 0.857143,
                    }
                ],
            }
        ],
    )

    summary = package_exact_neighborhood(input_path=input_path, output_dir=output_dir, summary_path=summary_path)

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["family"] == "exact-neighborhood-sharded"
    assert manifest["shard_strategy"] == "tmdb-id-modulo"
    assert manifest["shard_count"] == 512
    assert manifest["shard_key_width"] == 3
    assert manifest["shard_path_template"] == "shards/{shard_key}.json"

    payload = json.loads((output_dir / "shards" / "001.json").read_text(encoding="utf-8"))
    assert payload["shard_key"] == "001"
    assert payload["entry_count"] == 1
    payload = payload["entries"]["1"]
    assert payload["tmdb_id"] == 1
    assert payload["display_title"] == "The Chase"
    assert payload["neighbors"][0]["tmdb_id"] == 3
    assert payload["neighbors"][0]["display_title"] == "The Chaser"
    assert payload["similarity_semantics"] == "title-text-resemblance"
    assert summary["written_records"] == 1


def test_packaging_outputs_are_deterministic(tmp_path: Path) -> None:
    neighbors_path = tmp_path / "neighbors.ndjson"
    exact_a = tmp_path / "exact-a"
    exact_b = tmp_path / "exact-b"
    exact_summary_a = tmp_path / "exact-summary-a.json"
    exact_summary_b = tmp_path / "exact-summary-b.json"
    write_ndjson(
        neighbors_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "Ariel",
                "display_title": "Ariel",
                "normalized_compact_title": "ariel",
                "script_bucket": "Latin",
                "similarity_semantics": "title-text-resemblance",
                "top_k": 10,
                "similarity_floor": 0.2,
                "neighbors": [],
            }
        ],
    )

    package_exact_neighborhood(input_path=neighbors_path, output_dir=exact_a, summary_path=exact_summary_a)
    package_exact_neighborhood(input_path=neighbors_path, output_dir=exact_b, summary_path=exact_summary_b)

    assert (exact_a / "manifest.json").read_text(encoding="utf-8") == (exact_b / "manifest.json").read_text(encoding="utf-8")
    assert (exact_a / "shards" / "001.json").read_text(encoding="utf-8") == (
        exact_b / "shards" / "001.json"
    ).read_text(encoding="utf-8")


def test_package_multiscale_map_writes_overview_and_region_shards(tmp_path: Path) -> None:
    input_path = tmp_path / "layout.ndjson"
    output_dir = tmp_path / "multiscale-map"
    summary_path = tmp_path / "multiscale-summary.json"
    write_ndjson(
        input_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "Dracula",
                "display_title": "Dracula",
                "normalized_title": "dracula",
                "normalized_compact_title": "dracula",
                "script_bucket": "Latin",
                "cluster_id": "dracula-001",
                "cluster_label": "Dracula",
                "popularity": 88.1,
                "neighbor_count": 2,
                "x": 1.0,
                "y": 2.0,
            },
            {
                "tmdb_id": 2,
                "original_title": "Dracul",
                "display_title": "Dracul",
                "normalized_title": "dracul",
                "normalized_compact_title": "dracul",
                "script_bucket": "Latin",
                "cluster_id": "dracula-001",
                "cluster_label": "Dracula",
                "popularity": 12.5,
                "neighbor_count": 1,
                "x": 2.0,
                "y": 4.0,
            },
            {
                "tmdb_id": 3,
                "original_title": "Nosferatu",
                "display_title": "Nosferatu",
                "normalized_title": "nosferatu",
                "normalized_compact_title": "nosferatu",
                "script_bucket": "Latin",
                "cluster_id": "nosferatu-001",
                "cluster_label": "Nosferatu",
                "popularity": 6.0,
                "neighbor_count": 1,
                "x": -1.0,
                "y": 5.0,
            },
        ],
    )

    summary = package_multiscale_map(
        input_path=input_path,
        output_dir=output_dir,
        summary_path=summary_path,
        min_nodes_per_overview_cluster=2,
    )

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["family"] == "multiscale-map"
    assert manifest["overview"]["path"] == "overview.json"
    assert manifest["overview"]["cluster_count"] == 1
    assert manifest["overview"]["min_node_count"] == 2
    assert manifest["region_count"] == 2
    assert manifest["region_shards"]["shard_count"] == 1
    assert manifest["region_shards"]["regions_per_shard"] == 128
    assert manifest["region_shards"]["shard_key_width"] == 3
    assert manifest["region_shards"]["shard_path_template"] == "region-shards/{shard_key}.json"
    assert manifest["regions"][0]["shard_path"] == "region-shards/000.json"
    assert manifest["regions"][0]["entry_key"] == "dracula-001"

    overview = json.loads((output_dir / "overview.json").read_text(encoding="utf-8"))
    assert overview["scale"] == "coarse"
    assert overview["min_node_count"] == 2
    assert overview["total_cluster_count"] == 2
    assert [cluster["cluster_id"] for cluster in overview["clusters"]] == ["dracula-001"]
    assert "nodes" not in overview["clusters"][0]
    assert overview["clusters"][0]["label"] == "Dracula"
    assert overview["clusters"][0]["node_count"] == 2
    assert overview["clusters"][0]["shard_path"] == "region-shards/000.json"
    assert overview["clusters"][0]["entry_key"] == "dracula-001"

    region_shard = json.loads((output_dir / "region-shards" / "000.json").read_text(encoding="utf-8"))
    assert region_shard["family"] == "multiscale-map-region-shard"
    assert region_shard["shard_key"] == "000"
    assert region_shard["entry_count"] == 2
    latin_region = region_shard["entries"]["dracula-001"]
    assert latin_region["scale"] == "fine"
    assert latin_region["cluster_id"] == "dracula-001"
    assert [node["tmdb_id"] for node in latin_region["nodes"]] == [1, 2]
    assert latin_region["nodes"][0]["display_title"] == "Dracula"
    assert latin_region["nodes"][0]["popularity"] == 88.1
    assert summary["written_records"] == 3


def test_package_multiscale_map_is_deterministic(tmp_path: Path) -> None:
    input_path = tmp_path / "layout.ndjson"
    output_a = tmp_path / "multiscale-a"
    output_b = tmp_path / "multiscale-b"
    summary_a = tmp_path / "summary-a.json"
    summary_b = tmp_path / "summary-b.json"
    write_ndjson(
        input_path,
        [
            {
                "tmdb_id": 1,
                "original_title": "Ariel",
                "display_title": "Ariel",
                "normalized_title": "ariel",
                "normalized_compact_title": "ariel",
                "script_bucket": "Latin",
                "cluster_id": "ariel-001",
                "cluster_label": "Ariel",
                "neighbor_count": 0,
                "x": 0.0,
                "y": 0.0,
            }
        ],
    )

    package_multiscale_map(input_path=input_path, output_dir=output_a, summary_path=summary_a)
    package_multiscale_map(input_path=input_path, output_dir=output_b, summary_path=summary_b)

    assert (output_a / "manifest.json").read_text(encoding="utf-8") == (output_b / "manifest.json").read_text(encoding="utf-8")
    assert (output_a / "overview.json").read_text(encoding="utf-8") == (output_b / "overview.json").read_text(encoding="utf-8")
    assert (output_a / "region-shards" / "000.json").read_text(encoding="utf-8") == (
        output_b / "region-shards" / "000.json"
    ).read_text(encoding="utf-8")
