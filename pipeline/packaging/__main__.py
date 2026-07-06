from __future__ import annotations

import argparse
from pathlib import Path

from packaging import package_exact_neighborhood, package_multiscale_map, package_search_index


def main() -> None:
    parser = argparse.ArgumentParser(description="Package browser-facing search, multiscale-map, and exact-neighborhood artifacts.")
    parser.add_argument("--family", choices=["search-index", "multiscale-map", "exact-neighborhood"], required=True)
    parser.add_argument("--input", type=Path, required=True, help="Path to NDJSON input.")
    parser.add_argument("--output", type=Path, required=True, help="Path to JSON output file or output directory.")
    parser.add_argument("--summary", type=Path, required=True, help="Path to summary JSON output.")
    args = parser.parse_args()

    if args.family == "search-index":
        package_search_index(input_path=args.input, output_dir=args.output, summary_path=args.summary)
        return

    if args.family == "multiscale-map":
        package_multiscale_map(input_path=args.input, output_dir=args.output, summary_path=args.summary)
        return

    package_exact_neighborhood(input_path=args.input, output_dir=args.output, summary_path=args.summary)


if __name__ == "__main__":
    main()
