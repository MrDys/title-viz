from __future__ import annotations

import argparse
from pathlib import Path

from signatures import run_signature_stage


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate character shingles and MinHash signatures.")
    parser.add_argument("--input", type=Path, required=True, help="Path to canonical NDJSON input.")
    parser.add_argument("--output", type=Path, required=True, help="Path to signature NDJSON output.")
    parser.add_argument("--summary", type=Path, required=True, help="Path to summary JSON output.")
    parser.add_argument("--num-perm", type=int, default=128, help="Number of MinHash permutations.")
    parser.add_argument("--shingle-size", type=int, default=3, help="Character shingle size.")
    args = parser.parse_args()

    run_signature_stage(
        input_path=args.input,
        output_path=args.output,
        summary_path=args.summary,
        num_perm=args.num_perm,
        shingle_size=args.shingle_size,
    )


if __name__ == "__main__":
    main()
