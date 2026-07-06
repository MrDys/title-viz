from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

from datasketch import MinHash, MinHashLSHForest


@dataclass(frozen=True)
class CandidateSummary:
    source_path: str
    output_path: str
    summary_path: str
    processed_records: int
    written_records: int
    candidate_k: int


def _load_signature_rows(input_path: Path) -> list[dict]:
    with input_path.open("r", encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _build_minhash(row: dict) -> MinHash:
    return MinHash(num_perm=row["num_perm"], hashvalues=row["hash_values"])


def build_candidate_records(rows: list[dict], *, candidate_k: int = 32) -> list[dict]:
    rows_by_script: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        rows_by_script[row["script_bucket"]].append(row)

    candidate_records: list[dict] = []

    for script_bucket, script_rows in rows_by_script.items():
        forest = MinHashLSHForest(num_perm=script_rows[0]["num_perm"], l=min(8, script_rows[0]["num_perm"]))
        row_map = {row["tmdb_id"]: row for row in script_rows}
        minhashes: dict[int, MinHash] = {}
        for row in script_rows:
            minhash = _build_minhash(row)
            minhashes[row["tmdb_id"]] = minhash
            forest.add(str(row["tmdb_id"]), minhash)
        forest.index()

        query_k = min(len(script_rows), candidate_k + 1)
        for tmdb_id, row in row_map.items():
            result_ids = forest.query(minhashes[tmdb_id], query_k)
            ordered_candidates = []
            for candidate_id in result_ids:
                candidate_tmdb_id = int(candidate_id)
                if candidate_tmdb_id == tmdb_id:
                    continue
                candidate_row = row_map[candidate_tmdb_id]
                ordered_candidates.append(
                    {
                        "tmdb_id": candidate_tmdb_id,
                        "original_title": candidate_row["original_title"],
                        "display_title": candidate_row["display_title"],
                        "normalized_title": candidate_row["normalized_title"],
                        "normalized_compact_title": candidate_row["normalized_compact_title"],
                        "script_bucket": script_bucket,
                        "popularity": float(candidate_row.get("popularity", 0.0)),
                    }
                )
            candidate_records.append(
                {
                    "tmdb_id": row["tmdb_id"],
                    "original_title": row["original_title"],
                    "display_title": row["display_title"],
                    "normalized_title": row["normalized_title"],
                    "normalized_compact_title": row["normalized_compact_title"],
                    "script_bucket": row["script_bucket"],
                    "popularity": float(row.get("popularity", 0.0)),
                    "candidate_k": candidate_k,
                    "candidates": ordered_candidates[:candidate_k],
                }
            )

    candidate_records.sort(key=lambda item: item["tmdb_id"])
    return candidate_records


def run_candidate_stage(input_path: Path, output_path: Path, summary_path: Path, *, candidate_k: int = 32) -> dict:
    rows = _load_signature_rows(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    candidate_records = build_candidate_records(rows, candidate_k=candidate_k)

    with output_path.open("w", encoding="utf-8") as sink:
        for record in candidate_records:
            sink.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    summary = CandidateSummary(
        source_path=str(input_path),
        output_path=str(output_path),
        summary_path=str(summary_path),
        processed_records=len(rows),
        written_records=len(rows),
        candidate_k=candidate_k,
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "candidate stage complete "
        f"processed_records={len(rows)} written_records={len(rows)} candidate_k={candidate_k}"
    )
    return summary_dict
