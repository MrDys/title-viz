from __future__ import annotations

import argparse
from pathlib import Path

from neighbors import run_neighbor_stage


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate exact sparse neighborhoods from approximate candidates.")
    parser.add_argument("--input", type=Path, required=True, help="Path to candidate NDJSON input.")
    parser.add_argument("--output", type=Path, required=True, help="Path to neighborhood NDJSON output.")
    parser.add_argument("--summary", type=Path, required=True, help="Path to summary JSON output.")
    parser.add_argument("--shingle-size", type=int, default=3, help="Character shingle size for exact Jaccard scoring.")
    parser.add_argument("--top-k", type=int, default=20, help="Maximum neighbors to export per title.")
    parser.add_argument("--similarity-floor", type=float, default=0.2, help="Minimum similarity score to keep.")
    args = parser.parse_args()

    run_neighbor_stage(
        input_path=args.input,
        output_path=args.output,
        summary_path=args.summary,
        shingle_size=args.shingle_size,
        top_k=args.top_k,
        similarity_floor=args.similarity_floor,
    )


if __name__ == "__main__":
    main()
