from __future__ import annotations

import argparse
from pathlib import Path

from layout import run_layout_stage


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate authoritative 2D layout coordinates from sparse neighbor artifacts.")
    parser.add_argument("--input", type=Path, required=True, help="Path to neighbor NDJSON input.")
    parser.add_argument("--output", type=Path, required=True, help="Path to layout NDJSON output.")
    parser.add_argument("--summary", type=Path, required=True, help="Path to summary JSON output.")
    parser.add_argument("--random-seed", type=int, default=42, help="Deterministic seed for authoritative layout generation.")
    parser.add_argument("--min-dist", type=float, default=0.1, help="UMAP min_dist parameter for exported coordinates.")
    args = parser.parse_args()

    run_layout_stage(
        input_path=args.input,
        output_path=args.output,
        summary_path=args.summary,
        random_seed=args.random_seed,
        min_dist=args.min_dist,
    )


if __name__ == "__main__":
    main()
