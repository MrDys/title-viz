from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from clustering import run_clustering_stage
from ingest import run_ingest
from layout import run_layout_stage
from neighbors import run_neighbor_stage_from_signatures
from packaging import package_exact_neighborhood, package_multiscale_map
from signatures import run_signature_stage


@dataclass(frozen=True)
class ReleaseManifest:
    release_name: str
    source_path: str
    release_root: str
    pipeline_outputs: dict[str, dict[str, str]]
    browser_outputs: dict[str, dict[str, str]]
    parameters: dict[str, int | float | list[str]]


def run_release_build(
    *,
    input_path: Path,
    output_root: Path,
    release_name: str = "latin-catalog",
    candidate_k: int = 32,
    top_k: int = 20,
    similarity_floor: float = 0.2,
    random_seed: int = 42,
    num_perm: int = 128,
    shingle_size: int = 3,
    min_dist: float = 0.1,
    overview_similarity_floor: float = 0.55,
    max_nodes_per_constellation: int = 800,
    min_nodes_per_overview_cluster: int = 5,
    allowed_script_buckets: tuple[str, ...] = ("Latin",),
    min_popularity: float = 0.0,
) -> dict:
    release_root = output_root / "release" / release_name
    pipeline_root = release_root / "pipeline"
    browser_root = release_root / "browser"
    manifest_path = release_root / "manifest.json"
    release_root.mkdir(parents=True, exist_ok=True)

    ingest_output = pipeline_root / "ingest" / "canonical-records.ndjson"
    ingest_summary = pipeline_root / "ingest" / "summary.json"
    signature_output = pipeline_root / "signatures" / "signatures.ndjson"
    signature_summary = pipeline_root / "signatures" / "summary.json"
    neighbor_output = pipeline_root / "neighbors" / "neighbors.ndjson"
    neighbor_summary = pipeline_root / "neighbors" / "summary.json"
    layout_output = pipeline_root / "layout" / "layout.ndjson"
    layout_summary = pipeline_root / "layout" / "summary.json"
    clustering_output = pipeline_root / "clustering" / "constellations.ndjson"
    clustering_summary = pipeline_root / "clustering" / "summary.json"

    run_ingest(
        input_path=input_path,
        output_path=ingest_output,
        summary_path=ingest_summary,
        allowed_script_buckets=set(allowed_script_buckets),
        min_popularity=min_popularity,
    )
    run_signature_stage(
        input_path=ingest_output,
        output_path=signature_output,
        summary_path=signature_summary,
        num_perm=num_perm,
        shingle_size=shingle_size,
    )
    run_neighbor_stage_from_signatures(
        input_path=signature_output,
        output_path=neighbor_output,
        summary_path=neighbor_summary,
        candidate_k=candidate_k,
        shingle_size=shingle_size,
        top_k=top_k,
        similarity_floor=similarity_floor,
    )
    signature_output.unlink(missing_ok=True)
    run_layout_stage(
        input_path=neighbor_output,
        output_path=layout_output,
        summary_path=layout_summary,
        random_seed=random_seed,
        min_dist=min_dist,
        shingle_size=shingle_size,
    )
    run_clustering_stage(
        layout_input_path=layout_output,
        neighbor_input_path=neighbor_output,
        output_path=clustering_output,
        summary_path=clustering_summary,
        overview_similarity_floor=overview_similarity_floor,
        max_nodes_per_constellation=max_nodes_per_constellation,
    )

    multiscale_output = browser_root / "multiscale-map"
    multiscale_summary = browser_root / "multiscale-map" / "summary.json"
    exact_neighborhood_output = browser_root / "exact-neighborhood"
    exact_neighborhood_summary = browser_root / "exact-neighborhood" / "summary.json"

    package_multiscale_map(
        input_path=clustering_output,
        output_dir=multiscale_output,
        summary_path=multiscale_summary,
        min_nodes_per_overview_cluster=min_nodes_per_overview_cluster,
    )
    package_exact_neighborhood(input_path=neighbor_output, output_dir=exact_neighborhood_output, summary_path=exact_neighborhood_summary)

    manifest = ReleaseManifest(
        release_name=release_name,
        source_path=str(input_path),
        release_root=str(release_root),
        pipeline_outputs={
            "ingest": {"output": str(ingest_output), "summary": str(ingest_summary)},
            "neighbors": {"output": str(neighbor_output), "summary": str(neighbor_summary)},
            "layout": {"output": str(layout_output), "summary": str(layout_summary)},
            "clustering": {"output": str(clustering_output), "summary": str(clustering_summary)},
        },
        browser_outputs={
            "multiscale_map": {"output": str(multiscale_output), "summary": str(multiscale_summary)},
            "exact_neighborhood": {"output": str(exact_neighborhood_output), "summary": str(exact_neighborhood_summary)},
        },
        parameters={
            "candidate_k": candidate_k,
            "top_k": top_k,
            "similarity_floor": similarity_floor,
            "random_seed": random_seed,
            "num_perm": num_perm,
            "shingle_size": shingle_size,
            "min_dist": min_dist,
            "overview_similarity_floor": overview_similarity_floor,
            "max_nodes_per_constellation": max_nodes_per_constellation,
            "min_nodes_per_overview_cluster": min_nodes_per_overview_cluster,
            "allowed_script_buckets": list(allowed_script_buckets),
            "min_popularity": min_popularity,
        },
    )
    manifest_dict = asdict(manifest)
    manifest_path.write_text(json.dumps(manifest_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"release build complete release_name={release_name}")
    return manifest_dict
