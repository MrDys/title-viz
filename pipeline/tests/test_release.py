import json
from pathlib import Path

from release import run_release_build


def write_ndjson(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def test_run_release_build_writes_release_manifest_and_split_artifacts(tmp_path: Path) -> None:
    input_path = tmp_path / "source.ndjson"
    output_root = tmp_path / "release"
    write_ndjson(
      input_path,
      [
          {"id": 1, "original_title": "Dracula", "video": False},
          {"id": 2, "original_title": "Dracul", "video": False},
          {"id": 3, "original_title": "ドラキュラ", "video": False},
      ],
    )

    manifest = run_release_build(
        input_path=input_path,
        output_root=output_root,
        release_name="smoke",
        candidate_k=4,
        top_k=2,
        similarity_floor=0.2,
        random_seed=17,
        num_perm=32,
        shingle_size=3,
        min_dist=0.1,
    )

    manifest_path = output_root / "release" / "smoke" / "manifest.json"
    assert manifest_path.exists()
    assert manifest["release_name"] == "smoke"
    assert manifest["parameters"]["candidate_k"] == 4
    assert manifest["parameters"]["random_seed"] == 17
    assert manifest["parameters"]["overview_similarity_floor"] == 0.55
    assert manifest["parameters"]["min_nodes_per_overview_cluster"] == 5
    assert manifest["parameters"]["allowed_script_buckets"] == ["Latin"]
    assert sorted(manifest["browser_outputs"].keys()) == ["exact_neighborhood", "multiscale_map"]
    assert (output_root / "release" / "smoke" / "browser" / "multiscale-map" / "manifest.json").exists()
    assert (output_root / "release" / "smoke" / "browser" / "exact-neighborhood" / "manifest.json").exists()
    assert (output_root / "release" / "smoke" / "pipeline" / "clustering" / "constellations.ndjson").exists()
    ingest_records = [
        json.loads(line)
        for line in (output_root / "release" / "smoke" / "pipeline" / "ingest" / "canonical-records.ndjson").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert [record["tmdb_id"] for record in ingest_records] == [1, 2]


def test_run_release_build_is_deterministic_for_fixed_inputs(tmp_path: Path) -> None:
    input_path = tmp_path / "source.ndjson"
    output_a = tmp_path / "release-a"
    output_b = tmp_path / "release-b"
    write_ndjson(
        input_path,
        [
            {"id": 1, "original_title": "Ariel", "video": False},
            {"id": 2, "original_title": "Arielle", "video": False},
        ],
    )

    manifest_a = run_release_build(input_path=input_path, output_root=output_a, release_name="sample", random_seed=9, num_perm=32)
    manifest_b = run_release_build(input_path=input_path, output_root=output_b, release_name="sample", random_seed=9, num_perm=32)

    assert manifest_a["parameters"] == manifest_b["parameters"]
    assert json.loads((output_a / "release" / "sample" / "pipeline" / "layout" / "summary.json").read_text(encoding="utf-8"))["random_seed"] == 9
    assert (output_a / "release" / "sample" / "browser" / "multiscale-map" / "manifest.json").read_text(encoding="utf-8") == (
        output_b / "release" / "sample" / "browser" / "multiscale-map" / "manifest.json"
    ).read_text(encoding="utf-8")
    assert not (output_a / "release" / "sample" / "browser" / "search-index").exists()
