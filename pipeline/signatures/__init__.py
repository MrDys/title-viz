from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from datasketch import MinHash


@dataclass(frozen=True)
class SignatureSummary:
    source_path: str
    output_path: str
    summary_path: str
    processed_records: int
    written_records: int
    skipped_records: int
    malformed_lines: int
    num_perm: int
    shingle_size: int


def make_character_shingles(value: str, shingle_size: int) -> list[str]:
    if not value:
        return []
    if len(value) <= shingle_size:
        return [value]
    return sorted({value[index : index + shingle_size] for index in range(len(value) - shingle_size + 1)})


def build_signature_record(record: dict, *, num_perm: int, shingle_size: int) -> dict | None:
    tmdb_id = record.get("tmdb_id")
    normalized_compact_title = record.get("normalized_compact_title")
    if not isinstance(tmdb_id, int) or not isinstance(normalized_compact_title, str) or not normalized_compact_title:
        return None

    shingles = make_character_shingles(normalized_compact_title, shingle_size)
    if not shingles:
        return None

    minhash = MinHash(num_perm=num_perm)
    for shingle in shingles:
        minhash.update(shingle.encode("utf-8"))

    return {
        "tmdb_id": tmdb_id,
        "original_title": record["original_title"],
        "display_title": record["display_title"],
        "normalized_title": record["normalized_title"],
        "normalized_compact_title": normalized_compact_title,
        "script_bucket": record["script_bucket"],
        "popularity": float(record.get("popularity", 0.0)),
        "num_perm": num_perm,
        "shingle_size": shingle_size,
        "hash_values": [int(value) for value in minhash.hashvalues.tolist()],
    }


def run_signature_stage(
    input_path: Path,
    output_path: Path,
    summary_path: Path,
    *,
    num_perm: int = 128,
    shingle_size: int = 3,
) -> dict:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    processed_records = 0
    written_records = 0
    skipped_records = 0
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

            signature_record = build_signature_record(raw_record, num_perm=num_perm, shingle_size=shingle_size)
            if signature_record is None:
                skipped_records += 1
                print(f"skipped invalid signature input for tmdb_id={raw_record.get('tmdb_id')}", file=sys.stderr)
                continue

            sink.write(json.dumps(signature_record, ensure_ascii=False, sort_keys=True) + "\n")
            written_records += 1

    summary = SignatureSummary(
        source_path=str(input_path),
        output_path=str(output_path),
        summary_path=str(summary_path),
        processed_records=processed_records,
        written_records=written_records,
        skipped_records=skipped_records,
        malformed_lines=malformed_lines,
        num_perm=num_perm,
        shingle_size=shingle_size,
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "signature stage complete "
        f"processed_records={processed_records} written_records={written_records} "
        f"skipped_records={skipped_records} malformed_lines={malformed_lines}"
    )
    return summary_dict
