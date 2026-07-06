from __future__ import annotations

import argparse
from pathlib import Path

from ingest import run_ingest


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize the TMDB title dump into canonical records.")
    parser.add_argument("--input", type=Path, required=True, help="Path to the NDJSON source file.")
    parser.add_argument("--output", type=Path, required=True, help="Path to the canonical NDJSON output.")
    parser.add_argument("--summary", type=Path, required=True, help="Path to the JSON summary output.")
    args = parser.parse_args()
    run_ingest(input_path=args.input, output_path=args.output, summary_path=args.summary)


if __name__ == "__main__":
    main()
