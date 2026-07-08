from __future__ import annotations

import argparse
import json
from pathlib import Path

from common.normalization import detect_script_bucket


def _parse_thresholds(raw_thresholds: list[str] | None) -> list[float]:
    if not raw_thresholds:
        return [0.0, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0]
    return sorted({float(value) for value in raw_thresholds})


def _iter_records(input_path: Path):
    with input_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                payload = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"malformed JSON on line {line_number}") from exc
            yield payload


def analyze_popularity_thresholds(
    *,
    input_path: Path,
    thresholds: list[float],
    allowed_script_buckets: tuple[str, ...] = ("Latin",),
    include_video: bool = False,
) -> dict:
    threshold_buckets = {
        threshold: {
            "threshold": threshold,
            "matching_titles": 0,
            "matching_popularity_sum": 0.0,
        }
        for threshold in thresholds
    }
    allowed_buckets = set(allowed_script_buckets)

    total_records = 0
    matching_script_records = 0
    non_video_records = 0
    eligible_records = 0
    eligible_popularity_sum = 0.0

    for payload in _iter_records(input_path):
        total_records += 1
        original_title = payload.get("original_title")
        if not isinstance(original_title, str) or not original_title.strip():
            continue

        script_bucket = detect_script_bucket(original_title)
        if script_bucket not in allowed_buckets:
            continue
        matching_script_records += 1

        is_video = bool(payload.get("video", False))
        if not is_video:
            non_video_records += 1
        if is_video and not include_video:
            continue

        eligible_records += 1
        popularity = float(payload.get("popularity", 0.0) or 0.0)
        eligible_popularity_sum += popularity

        for threshold in thresholds:
            if popularity < threshold:
                continue
            threshold_buckets[threshold]["matching_titles"] += 1
            threshold_buckets[threshold]["matching_popularity_sum"] += popularity

    analyses = []
    for threshold in thresholds:
        bucket = threshold_buckets[threshold]
        matching_titles = bucket["matching_titles"]
        analyses.append(
            {
                "threshold": threshold,
                "matching_titles": matching_titles,
                "retention_vs_eligible": 0.0 if eligible_records == 0 else round(matching_titles / eligible_records, 6),
                "retention_vs_total": 0.0 if total_records == 0 else round(matching_titles / total_records, 6),
                "matching_popularity_sum": round(bucket["matching_popularity_sum"], 6),
            }
        )

    return {
        "source_path": str(input_path),
        "allowed_script_buckets": list(allowed_script_buckets),
        "include_video": include_video,
        "total_records": total_records,
        "matching_script_records": matching_script_records,
        "non_video_records_with_matching_script": non_video_records,
        "eligible_records": eligible_records,
        "eligible_popularity_sum": round(eligible_popularity_sum, 6),
        "thresholds": analyses,
    }


def _print_report(analysis: dict) -> None:
    print(
        "popularity analysis complete "
        f"total_records={analysis['total_records']} "
        f"matching_script_records={analysis['matching_script_records']} "
        f"eligible_records={analysis['eligible_records']}"
    )
    for threshold in analysis["thresholds"]:
        print(
            "threshold "
            f"value={threshold['threshold']:.2f} "
            f"matching_titles={threshold['matching_titles']} "
            f"retention_vs_eligible={threshold['retention_vs_eligible']:.6f} "
            f"retention_vs_total={threshold['retention_vs_total']:.6f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze popularity cutoffs for public title-atlas release candidates.")
    parser.add_argument("--input", type=Path, required=True, help="Path to the source NDJSON corpus.")
    parser.add_argument(
        "--threshold",
        action="append",
        dest="thresholds",
        help="Popularity threshold to evaluate. Repeat to evaluate multiple values.",
    )
    parser.add_argument(
        "--script-bucket",
        action="append",
        dest="script_buckets",
        help="Include only the given script bucket. Defaults to Latin only.",
    )
    parser.add_argument("--include-video", action="store_true", help="Include video records in the eligible corpus.")
    parser.add_argument("--json", action="store_true", help="Print the analysis as JSON instead of a text report.")
    args = parser.parse_args()

    analysis = analyze_popularity_thresholds(
        input_path=args.input,
        thresholds=_parse_thresholds(args.thresholds),
        allowed_script_buckets=tuple(args.script_buckets or ["Latin"]),
        include_video=args.include_video,
    )

    if args.json:
        print(json.dumps(analysis, ensure_ascii=False, indent=2, sort_keys=True))
        return

    _print_report(analysis)


if __name__ == "__main__":
    main()
