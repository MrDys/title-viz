from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from common.normalization import compact_normalized_title, detect_script_bucket, normalize_title_for_lookup


@dataclass(frozen=True)
class IngestSummary:
    source_path: str
    output_path: str
    summary_path: str
    processed_records: int
    written_records: int
    skipped_records: int
    filtered_records: int
    malformed_lines: int


def build_canonical_record(record: dict) -> dict | None:
    tmdb_id = record.get("id")
    original_title = record.get("original_title")
    if not isinstance(tmdb_id, int) or not isinstance(original_title, str) or not original_title:
        return None
    popularity = record.get("popularity", 0.0)
    if not isinstance(popularity, (int, float)):
        popularity = 0.0

    return {
        "tmdb_id": tmdb_id,
        "original_title": original_title,
        "display_title": original_title,
        "normalized_title": normalize_title_for_lookup(original_title),
        "normalized_compact_title": compact_normalized_title(original_title),
        "script_bucket": detect_script_bucket(original_title),
        "is_video": bool(record.get("video", False)),
        "popularity": float(popularity),
    }


def run_ingest(
    input_path: Path,
    output_path: Path,
    summary_path: Path,
    *,
    allowed_script_buckets: set[str] | None = None,
    min_popularity: float = 0.0,
) -> dict:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    processed_records = 0
    written_records = 0
    skipped_records = 0
    filtered_records = 0
    malformed_lines = 0

    with input_path.open("r", encoding="utf-8") as source, output_path.open("w", encoding="utf-8") as sink:
        for line_number, line in enumerate(source, start=1):
            processed_records += 1
            try:
                raw_record = json.loads(line)
            except json.JSONDecodeError as exc:
                malformed_lines += 1
                print(f"malformed line {line_number}: {exc.msg}", file=sys.stderr)
                continue

            canonical = build_canonical_record(raw_record)
            if canonical is None:
                skipped_records += 1
                print(f"skipped invalid record on line {line_number}", file=sys.stderr)
                continue

            if allowed_script_buckets is not None and canonical["script_bucket"] not in allowed_script_buckets:
                filtered_records += 1
                continue
            if canonical["popularity"] < min_popularity:
                filtered_records += 1
                continue

            sink.write(json.dumps(canonical, ensure_ascii=False, sort_keys=True) + "\n")
            written_records += 1

    summary = IngestSummary(
        source_path=str(input_path),
        output_path=str(output_path),
        summary_path=str(summary_path),
        processed_records=processed_records,
        written_records=written_records,
        skipped_records=skipped_records,
        filtered_records=filtered_records,
        malformed_lines=malformed_lines,
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "ingest complete "
        f"processed_records={processed_records} written_records={written_records} "
        f"skipped_records={skipped_records} filtered_records={filtered_records} malformed_lines={malformed_lines}"
    )
    return summary_dict
