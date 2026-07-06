from __future__ import annotations

import argparse
from pathlib import Path

from candidates import run_candidate_stage


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate approximate title candidate sets with MinHashLSHForest.")
    parser.add_argument("--input", type=Path, required=True, help="Path to signature NDJSON input.")
    parser.add_argument("--output", type=Path, required=True, help="Path to candidate NDJSON output.")
    parser.add_argument("--summary", type=Path, required=True, help="Path to summary JSON output.")
    parser.add_argument("--candidate-k", type=int, default=32, help="Maximum candidates to export per title.")
    args = parser.parse_args()

    run_candidate_stage(
        input_path=args.input,
        output_path=args.output,
        summary_path=args.summary,
        candidate_k=args.candidate_k,
    )


if __name__ == "__main__":
    main()
