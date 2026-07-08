from __future__ import annotations

import argparse
from pathlib import Path

from release import run_release_build


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a deterministic staged release build for the title atlas.")
    parser.add_argument("--input", type=Path, required=True, help="Path to the source NDJSON corpus.")
    parser.add_argument("--output-root", type=Path, required=True, help="Root directory that will receive the release build.")
    parser.add_argument("--release-name", default="latin-catalog", help="Stable release identifier for this build.")
    parser.add_argument("--candidate-k", type=int, default=32)
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--similarity-floor", type=float, default=0.2)
    parser.add_argument("--random-seed", type=int, default=42)
    parser.add_argument("--num-perm", type=int, default=128)
    parser.add_argument("--shingle-size", type=int, default=3)
    parser.add_argument("--min-dist", type=float, default=0.1)
    parser.add_argument("--overview-similarity-floor", type=float, default=0.55)
    parser.add_argument("--max-nodes-per-constellation", type=int, default=800)
    parser.add_argument("--min-nodes-per-overview-cluster", type=int, default=5)
    parser.add_argument("--min-popularity", type=float, default=0.0)
    parser.add_argument(
        "--script-bucket",
        action="append",
        dest="script_buckets",
        help="Include only the given script bucket. Repeat to include more than one bucket. Defaults to Latin only.",
    )
    args = parser.parse_args()

    run_release_build(
        input_path=args.input,
        output_root=args.output_root,
        release_name=args.release_name,
        candidate_k=args.candidate_k,
        top_k=args.top_k,
        similarity_floor=args.similarity_floor,
        random_seed=args.random_seed,
        num_perm=args.num_perm,
        shingle_size=args.shingle_size,
        min_dist=args.min_dist,
        overview_similarity_floor=args.overview_similarity_floor,
        max_nodes_per_constellation=args.max_nodes_per_constellation,
        min_nodes_per_overview_cluster=args.min_nodes_per_overview_cluster,
        allowed_script_buckets=tuple(args.script_buckets or ["Latin"]),
        min_popularity=args.min_popularity,
    )


if __name__ == "__main__":
    main()
