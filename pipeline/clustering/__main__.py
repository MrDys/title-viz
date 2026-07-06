from __future__ import annotations

import argparse
from pathlib import Path

from clustering import run_clustering_stage


def main() -> None:
    parser = argparse.ArgumentParser(description="Assign layout rows to similarity-derived constellations.")
    parser.add_argument("--layout-input", type=Path, required=True, help="Path to layout NDJSON input.")
    parser.add_argument("--neighbor-input", type=Path, required=True, help="Path to neighbor NDJSON input.")
    parser.add_argument("--output", type=Path, required=True, help="Path to clustered NDJSON output.")
    parser.add_argument("--summary", type=Path, required=True, help="Path to summary JSON output.")
    parser.add_argument("--overview-similarity-floor", type=float, default=0.55, help="Minimum exact similarity for overview clustering edges.")
    parser.add_argument("--max-nodes-per-constellation", type=int, default=800, help="Maximum titles per exported constellation region.")
    parser.add_argument("--allow-non-mutual", action="store_true", help="Allow one-way neighbor edges in overview clustering.")
    args = parser.parse_args()

    run_clustering_stage(
        layout_input_path=args.layout_input,
        neighbor_input_path=args.neighbor_input,
        output_path=args.output,
        summary_path=args.summary,
        overview_similarity_floor=args.overview_similarity_floor,
        max_nodes_per_constellation=args.max_nodes_per_constellation,
        mutual_only=not args.allow_non_mutual,
    )


if __name__ == "__main__":
    main()
