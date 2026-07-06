from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class LayoutSummary:
    source_path: str
    output_path: str
    summary_path: str
    processed_records: int
    written_records: int
    algorithm: str
    random_seed: int
    n_neighbors: int
    min_dist: float


def _iter_neighbor_rows(input_path: Path):
    with input_path.open("r", encoding="utf-8") as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def _stable_hash(value: str, *, random_seed: int) -> int:
    digest = hashlib.blake2b(
        f"{random_seed}:{value}".encode("utf-8"),
        digest_size=8,
    ).digest()
    return int.from_bytes(digest, byteorder="big", signed=False)


def _make_character_shingles(value: str, shingle_size: int) -> list[str]:
    if not value:
        return []
    if len(value) <= shingle_size:
        return [value]
    return [value[index : index + shingle_size] for index in range(len(value) - shingle_size + 1)]


def _feature_slot(feature: str, *, random_seed: int, sketch_dimensions: int) -> tuple[int, float]:
    hashed = _stable_hash(feature, random_seed=random_seed)
    slot = hashed % sketch_dimensions
    sign = 1.0 if ((hashed >> 8) & 1) == 0 else -1.0
    return slot, sign


def _accumulate_title(
    sketch: np.ndarray,
    *,
    compact_title: str,
    weight: float,
    random_seed: int,
    sketch_dimensions: int,
    shingle_size: int,
) -> None:
    if not compact_title or weight <= 0:
        return

    for shingle in _make_character_shingles(compact_title, shingle_size):
        slot, sign = _feature_slot(
            f"title:{shingle}",
            random_seed=random_seed,
            sketch_dimensions=sketch_dimensions,
        )
        sketch[slot] += weight * sign


def _basis_vectors(*, random_seed: int, sketch_dimensions: int) -> tuple[np.ndarray, np.ndarray]:
    basis_x = np.zeros(sketch_dimensions, dtype=np.float32)
    basis_y = np.zeros(sketch_dimensions, dtype=np.float32)
    tau = math.tau

    for index in range(sketch_dimensions):
        hashed = _stable_hash(f"basis:{index}", random_seed=random_seed)
        angle = ((hashed % 1_000_003) / 1_000_003.0) * tau
        basis_x[index] = math.cos(angle)
        basis_y[index] = math.sin(angle)

    return basis_x, basis_y


def _fallback_coordinate(tmdb_id: int, *, random_seed: int) -> tuple[float, float]:
    hashed = _stable_hash(f"fallback:{tmdb_id}", random_seed=random_seed)
    angle = ((hashed % 1_000_003) / 1_000_003.0) * math.tau
    return round(math.cos(angle) * 0.001, 6), round(math.sin(angle) * 0.001, 6)


def _project_row(
    row: dict,
    *,
    basis_x: np.ndarray,
    basis_y: np.ndarray,
    random_seed: int,
    sketch_dimensions: int,
    shingle_size: int,
) -> tuple[float, float]:
    sketch = np.zeros(sketch_dimensions, dtype=np.float32)
    _accumulate_title(
        sketch,
        compact_title=row.get("normalized_compact_title", ""),
        weight=1.0,
        random_seed=random_seed,
        sketch_dimensions=sketch_dimensions,
        shingle_size=shingle_size,
    )

    neighbors = sorted(
        row.get("neighbors", []),
        key=lambda item: (-float(item["exact_similarity"]), int(item["tmdb_id"])),
    )
    for neighbor in neighbors:
        similarity = float(neighbor["exact_similarity"])
        title_weight = 0.85 * similarity
        _accumulate_title(
            sketch,
            compact_title=neighbor.get("normalized_compact_title", ""),
            weight=title_weight,
            random_seed=random_seed,
            sketch_dimensions=sketch_dimensions,
            shingle_size=shingle_size,
        )

        slot, sign = _feature_slot(
            f"neighbor:{neighbor['tmdb_id']}",
            random_seed=random_seed,
            sketch_dimensions=sketch_dimensions,
        )
        sketch[slot] += 0.35 * similarity * sign

    magnitude = float(np.linalg.norm(sketch))
    if magnitude == 0.0:
        return _fallback_coordinate(int(row["tmdb_id"]), random_seed=random_seed)

    normalized = sketch / magnitude
    x = float(np.dot(normalized, basis_x))
    y = float(np.dot(normalized, basis_y))

    jitter_x, jitter_y = _fallback_coordinate(int(row["tmdb_id"]), random_seed=random_seed)
    neighbor_scale = 1.0 + (min(len(neighbors), 20) * 0.03)

    return (
        round((x / neighbor_scale) + jitter_x, 6),
        round((y / neighbor_scale) + jitter_y, 6),
    )


def run_layout_stage(
    input_path: Path,
    output_path: Path,
    summary_path: Path,
    *,
    random_seed: int = 42,
    min_dist: float = 0.1,
    shingle_size: int = 3,
    sketch_dimensions: int = 64,
) -> dict:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    basis_x, basis_y = _basis_vectors(random_seed=random_seed, sketch_dimensions=sketch_dimensions)
    processed_records = 0
    written_records = 0
    max_neighbor_count = 0

    with output_path.open("w", encoding="utf-8") as sink:
        for row in _iter_neighbor_rows(input_path):
            processed_records += 1
            neighbor_count = len(row.get("neighbors", []))
            max_neighbor_count = max(max_neighbor_count, neighbor_count)
            x, y = _project_row(
                row,
                basis_x=basis_x,
                basis_y=basis_y,
                random_seed=random_seed,
                sketch_dimensions=sketch_dimensions,
                shingle_size=shingle_size,
            )
            record = {
                "tmdb_id": row["tmdb_id"],
                "original_title": row["original_title"],
                "display_title": row["display_title"],
                "normalized_title": row["normalized_title"],
                "normalized_compact_title": row["normalized_compact_title"],
                "script_bucket": row["script_bucket"],
                "popularity": float(row.get("popularity", 0.0)),
                "neighbor_count": neighbor_count,
                "x": x,
                "y": y,
            }
            sink.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
            written_records += 1

    summary = LayoutSummary(
        source_path=str(input_path),
        output_path=str(output_path),
        summary_path=str(summary_path),
        processed_records=processed_records,
        written_records=written_records,
        algorithm="hashed-neighborhood-projection",
        random_seed=random_seed,
        n_neighbors=max_neighbor_count,
        min_dist=min_dist,
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "layout stage complete "
        f"processed_records={processed_records} written_records={written_records} "
        f"random_seed={random_seed} n_neighbors={max_neighbor_count}"
    )
    return summary_dict
