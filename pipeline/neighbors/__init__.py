from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from candidates import build_candidate_records
from similarity import build_stem_document_frequencies, title_similarity_score


@dataclass(frozen=True)
class NeighborSummary:
    source_path: str
    output_path: str
    summary_path: str
    processed_records: int
    written_records: int
    shingle_size: int
    top_k: int
    similarity_floor: float


def _load_candidate_rows(input_path: Path) -> list[dict]:
    with input_path.open("r", encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _load_signature_rows(input_path: Path) -> list[dict]:
    with input_path.open("r", encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _write_neighbor_rows(
    rows: list[dict],
    output_path: Path,
    summary_path: Path,
    *,
    source_path: Path,
    shingle_size: int,
    top_k: int,
    similarity_floor: float,
) -> dict:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    corpus_titles = [row["normalized_title"] for row in rows]
    document_frequencies = build_stem_document_frequencies(corpus_titles)
    corpus_size = len(corpus_titles)

    with output_path.open("w", encoding="utf-8") as sink:
        for row in sorted(rows, key=lambda item: item["tmdb_id"]):
            scored_neighbors = []
            for candidate in row["candidates"]:
                score = title_similarity_score(
                    row["normalized_title"],
                    candidate["normalized_title"],
                    left_compact_title=row["normalized_compact_title"],
                    right_compact_title=candidate["normalized_compact_title"],
                    document_frequencies=document_frequencies,
                    corpus_size=corpus_size,
                    shingle_size=shingle_size,
                )
                if score < similarity_floor:
                    continue
                scored_neighbors.append(
                    {
                        "tmdb_id": candidate["tmdb_id"],
                        "original_title": candidate["original_title"],
                        "display_title": candidate["display_title"],
                        "normalized_title": candidate["normalized_title"],
                        "normalized_compact_title": candidate["normalized_compact_title"],
                        "script_bucket": candidate["script_bucket"],
                        "popularity": float(candidate.get("popularity", 0.0)),
                        "exact_similarity": score,
                    }
                )

            scored_neighbors.sort(key=lambda item: (-item["exact_similarity"], item["tmdb_id"]))
            exported_neighbors = scored_neighbors[:top_k]

            record = {
                "tmdb_id": row["tmdb_id"],
                "original_title": row["original_title"],
                "display_title": row["display_title"],
                "normalized_title": row["normalized_title"],
                "normalized_compact_title": row["normalized_compact_title"],
                "script_bucket": row["script_bucket"],
                "popularity": float(row.get("popularity", 0.0)),
                "similarity_semantics": "title-text-resemblance",
                "top_k": top_k,
                "similarity_floor": similarity_floor,
                "neighbors": exported_neighbors,
            }
            sink.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    summary = NeighborSummary(
        source_path=str(source_path),
        output_path=str(output_path),
        summary_path=str(summary_path),
        processed_records=len(rows),
        written_records=len(rows),
        shingle_size=shingle_size,
        top_k=top_k,
        similarity_floor=similarity_floor,
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "neighbor stage complete "
        f"processed_records={len(rows)} written_records={len(rows)} "
        f"top_k={top_k} similarity_floor={similarity_floor}"
    )
    return summary_dict


def run_neighbor_stage(
    input_path: Path,
    output_path: Path,
    summary_path: Path,
    *,
    shingle_size: int = 3,
    top_k: int = 20,
    similarity_floor: float = 0.2,
) -> dict:
    rows = _load_candidate_rows(input_path)
    return _write_neighbor_rows(
        rows,
        output_path,
        summary_path,
        source_path=input_path,
        shingle_size=shingle_size,
        top_k=top_k,
        similarity_floor=similarity_floor,
    )


def run_neighbor_stage_from_signatures(
    input_path: Path,
    output_path: Path,
    summary_path: Path,
    *,
    candidate_k: int = 32,
    shingle_size: int = 3,
    top_k: int = 20,
    similarity_floor: float = 0.2,
) -> dict:
    signature_rows = _load_signature_rows(input_path)
    candidate_rows = build_candidate_records(signature_rows, candidate_k=candidate_k)
    return _write_neighbor_rows(
        candidate_rows,
        output_path,
        summary_path,
        source_path=input_path,
        shingle_size=shingle_size,
        top_k=top_k,
        similarity_floor=similarity_floor,
    )
