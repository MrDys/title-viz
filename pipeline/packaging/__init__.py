from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

_LABEL_STOPWORDS = {
    "a",
    "an",
    "and",
    "at",
    "by",
    "da",
    "de",
    "del",
    "des",
    "di",
    "el",
    "for",
    "from",
    "ii",
    "iii",
    "in",
    "la",
    "las",
    "le",
    "los",
    "of",
    "on",
    "part",
    "the",
    "to",
    "un",
    "une",
    "with",
    "y",
}
_TOKEN_PATTERN = re.compile(r"[\w']+", re.UNICODE)


@dataclass(frozen=True)
class PackagingSummary:
    source_path: str
    output_path: str
    summary_path: str
    written_records: int
    family: str


def _load_ndjson(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _bucket_key(script_bucket: str) -> str:
    return script_bucket.casefold().replace(" ", "-")


def _encode_shard_key(prefix: str) -> str:
    return "-".join(f"{ord(character):06x}" for character in prefix)


def _base_prefix(value: str) -> str:
    if not value:
        return "_"
    return value[:1] if len(value) == 1 else value[:2]


def _region_bounds(group: list[dict]) -> dict:
    return {
        "min_x": round(min(row["x"] for row in group), 6),
        "max_x": round(max(row["x"] for row in group), 6),
        "min_y": round(min(row["y"] for row in group), 6),
        "max_y": round(max(row["y"] for row in group), 6),
    }


def _label_tokens(row: dict) -> list[str]:
    normalized_title = row.get("normalized_title", "")
    if not isinstance(normalized_title, str):
        return []
    tokens = []
    for token in _TOKEN_PATTERN.findall(normalized_title):
        if len(token) <= 1 or token in _LABEL_STOPWORDS or token.isdigit():
            continue
        tokens.append(token)
    return tokens


def _format_label(token: str) -> str:
    if token.isascii():
        return token.title()
    return token


def _derive_region_label(group: list[dict]) -> str:
    token_counts: dict[str, int] = {}
    for row in group:
        seen = set()
        for token in _label_tokens(row):
            if token in seen:
                continue
            token_counts[token] = token_counts.get(token, 0) + 1
            seen.add(token)

    if token_counts:
        best_token = sorted(token_counts.items(), key=lambda item: (-item[1], item[0]))[0][0]
        return _format_label(best_token)

    fallback_row = sorted(
        group,
        key=lambda row: (-row.get("neighbor_count", 0), row["display_title"], row["tmdb_id"]),
    )[0]
    return fallback_row["display_title"]


def _partition_group(group: list[dict], *, max_nodes_per_region: int) -> list[list[dict]]:
    ordered_group = sorted(group, key=lambda row: row["tmdb_id"])
    if len(ordered_group) <= max_nodes_per_region:
        return [ordered_group]

    span_x = max(row["x"] for row in ordered_group) - min(row["x"] for row in ordered_group)
    span_y = max(row["y"] for row in ordered_group) - min(row["y"] for row in ordered_group)
    axis = "x" if span_x >= span_y else "y"
    sorted_group = sorted(ordered_group, key=lambda row: (row[axis], row["tmdb_id"]))
    midpoint = len(sorted_group) // 2
    left = sorted_group[:midpoint]
    right = sorted_group[midpoint:]

    if not left or not right:
        chunked = []
        for start in range(0, len(sorted_group), max_nodes_per_region):
            chunked.append(sorted_group[start : start + max_nodes_per_region])
        return chunked

    return _partition_group(left, max_nodes_per_region=max_nodes_per_region) + _partition_group(
        right,
        max_nodes_per_region=max_nodes_per_region,
    )


def _build_region_descriptors(rows: list[dict], *, max_nodes_per_region: int = 4000) -> list[dict]:
    grouped_rows: dict[str, list[dict]] = {}
    for row in sorted(rows, key=lambda item: (item["script_bucket"], item["tmdb_id"])):
        grouped_rows.setdefault(row["script_bucket"], []).append(row)

    descriptors: list[dict] = []
    for script_bucket, group in sorted(grouped_rows.items(), key=lambda item: item[0]):
        partitions = _partition_group(group, max_nodes_per_region=max_nodes_per_region)
        bucket_key = _bucket_key(script_bucket)
        sorted_partitions = sorted(
            partitions,
            key=lambda partition: (
                round(sum(row["x"] for row in partition) / len(partition), 6),
                round(sum(row["y"] for row in partition) / len(partition), 6),
                partition[0]["tmdb_id"],
            ),
        )
        for index, partition in enumerate(sorted_partitions, start=1):
            cluster_id = f"{bucket_key}-{index:03d}"
            region_path = f"regions/{cluster_id}.json"
            descriptors.append(
                {
                    "cluster_id": cluster_id,
                    "label": _derive_region_label(partition),
                    "script_bucket": script_bucket,
                    "node_count": len(partition),
                    "centroid": {
                        "x": round(sum(row["x"] for row in partition) / len(partition), 6),
                        "y": round(sum(row["y"] for row in partition) / len(partition), 6),
                    },
                    "bounds": _region_bounds(partition),
                    "path": region_path,
                    "nodes": sorted(partition, key=lambda row: row["tmdb_id"]),
                }
            )
    return descriptors


def _build_clustered_region_descriptors(rows: list[dict]) -> list[dict]:
    grouped_rows: dict[str, list[dict]] = {}
    for row in sorted(rows, key=lambda item: (item["cluster_id"], item["tmdb_id"])):
        grouped_rows.setdefault(row["cluster_id"], []).append(row)

    descriptors: list[dict] = []
    for cluster_id, group in sorted(grouped_rows.items(), key=lambda item: item[0]):
        label = group[0].get("cluster_label") or _derive_region_label(group)
        descriptors.append(
            {
                "cluster_id": cluster_id,
                "label": label,
                "script_bucket": group[0]["script_bucket"],
                "node_count": len(group),
                "centroid": {
                    "x": round(sum(row["x"] for row in group) / len(group), 6),
                    "y": round(sum(row["y"] for row in group) / len(group), 6),
                },
                "bounds": _region_bounds(group),
                "path": f"regions/{cluster_id}.json",
                "nodes": sorted(group, key=lambda row: row["tmdb_id"]),
            }
        )
    return descriptors


def _split_search_entries(
    entries: list[dict],
    *,
    prefix: str,
    max_entries_per_shard: int,
    split_prefixes: set[str],
) -> list[tuple[str, list[dict]]]:
    if len(entries) <= max_entries_per_shard or prefix == "_":
        return [(prefix, entries)]

    split_prefixes.add(prefix)
    grouped: dict[str, list[dict]] = {}
    for entry in entries:
        compact = entry["lookup_terms"][1] if len(entry["lookup_terms"]) > 1 else ""
        if len(compact) > len(prefix):
            next_prefix = compact[: len(prefix) + 1]
        else:
            next_prefix = prefix
        grouped.setdefault(next_prefix, []).append(entry)

    shards: list[tuple[str, list[dict]]] = []
    for next_prefix, grouped_entries in sorted(grouped.items(), key=lambda item: item[0]):
        if next_prefix == prefix:
            shards.append((next_prefix, grouped_entries))
        else:
            shards.extend(
                _split_search_entries(
                    grouped_entries,
                    prefix=next_prefix,
                    max_entries_per_shard=max_entries_per_shard,
                    split_prefixes=split_prefixes,
                )
            )
    return shards


def package_search_index(input_path: Path, output_dir: Path, summary_path: Path, *, max_entries_per_shard: int = 512) -> dict:
    rows = _load_ndjson(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    shards_dir = output_dir / "shards"
    shards_dir.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    region_descriptors = _build_region_descriptors(rows)
    location_by_tmdb_id = {
        node["tmdb_id"]: {"cluster_id": descriptor["cluster_id"], "region_path": descriptor["path"]}
        for descriptor in region_descriptors
        for node in descriptor["nodes"]
    }

    bucket_entries: dict[tuple[str, str], list[dict]] = {}
    for row in sorted(rows, key=lambda item: item["tmdb_id"]):
        lookup_terms = [row["normalized_title"], row["normalized_compact_title"]]
        lookup_terms = [term for term in lookup_terms if term]
        location = location_by_tmdb_id[row["tmdb_id"]]
        entry = {
            "tmdb_id": row["tmdb_id"],
            "display_title": row["display_title"],
            "original_title": row["original_title"],
            "script_bucket": row["script_bucket"],
            "lookup_terms": lookup_terms,
            "cluster_id": location["cluster_id"],
            "region_path": location["region_path"],
        }
        bucket_key = _bucket_key(row["script_bucket"])
        bucket_entries.setdefault((row["script_bucket"], bucket_key), []).append(entry)

    manifest_buckets = []
    for (script_bucket, bucket_key), entries in sorted(bucket_entries.items(), key=lambda item: item[0][1]):
        root_groups: dict[str, list[dict]] = {}
        for entry in entries:
            compact = entry["lookup_terms"][1] if len(entry["lookup_terms"]) > 1 else ""
            root_groups.setdefault(_base_prefix(compact), []).append(entry)

        split_prefixes: set[str] = set()
        shard_keys: set[str] = set()
        shard_count = 0
        for root_prefix, root_entries in sorted(root_groups.items(), key=lambda item: item[0]):
            shards = _split_search_entries(
                root_entries,
                prefix=root_prefix,
                max_entries_per_shard=max_entries_per_shard,
                split_prefixes=split_prefixes,
            )
            for prefix, shard_entries in shards:
                shard_key = _encode_shard_key(prefix)
                shard_keys.add(shard_key)
                shard_payload = {
                    "family": "search-index-shard",
                    "script_bucket": script_bucket,
                    "bucket_key": bucket_key,
                    "shard_key": shard_key,
                    "entries": shard_entries,
                }
                destination = shards_dir / bucket_key / f"{shard_key}.json"
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(json.dumps(shard_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                shard_count += 1

        manifest_buckets.append(
            {
                "script_bucket": script_bucket,
                "bucket_key": bucket_key,
                "prefix_strategy": "adaptive-compact-prefix",
                "split_prefixes": sorted(_encode_shard_key(prefix) for prefix in split_prefixes),
                "shard_keys": sorted(shard_keys),
                "shard_count": shard_count,
            }
        )

    manifest = {
        "family": "search-index-sharded",
        "shard_strategy": "adaptive-compact-prefix",
        "buckets": manifest_buckets,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary = PackagingSummary(
        source_path=str(input_path),
        output_path=str(output_dir),
        summary_path=str(summary_path),
        written_records=len(rows),
        family="search-index",
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"packaging complete family=search-index written_records={len(rows)}")
    return summary_dict


def package_exact_neighborhood(input_path: Path, output_dir: Path, summary_path: Path) -> dict:
    rows = _load_ndjson(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    manifest_entries = []
    for row in sorted(rows, key=lambda item: item["tmdb_id"]):
        payload = {
            "tmdb_id": row["tmdb_id"],
            "display_title": row["display_title"],
            "original_title": row["original_title"],
            "script_bucket": row["script_bucket"],
            "similarity_semantics": row["similarity_semantics"],
            "top_k": row["top_k"],
            "similarity_floor": row["similarity_floor"],
            "neighbors": row["neighbors"],
        }
        file_name = f"{row['tmdb_id']}.json"
        (output_dir / file_name).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        manifest_entries.append({"tmdb_id": row["tmdb_id"], "path": file_name})

    manifest = {"family": "exact-neighborhood", "entries": manifest_entries}
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    summary = PackagingSummary(
        source_path=str(input_path),
        output_path=str(output_dir),
        summary_path=str(summary_path),
        written_records=len(rows),
        family="exact-neighborhood",
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"packaging complete family=exact-neighborhood written_records={len(rows)}")
    return summary_dict


def package_multiscale_map(
    input_path: Path,
    output_dir: Path,
    summary_path: Path,
    *,
    max_nodes_per_region: int = 4000,
    min_nodes_per_overview_cluster: int = 5,
) -> dict:
    rows = _load_ndjson(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    regions_dir = output_dir / "regions"
    regions_dir.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    if rows and all("cluster_id" in row for row in rows):
        region_descriptors = _build_clustered_region_descriptors(rows)
    else:
        region_descriptors = _build_region_descriptors(rows, max_nodes_per_region=max_nodes_per_region)

    overview_candidates = []
    for descriptor in region_descriptors:
        overview_candidates.append(
            {
                "cluster_id": descriptor["cluster_id"],
                "label": descriptor["label"],
                "node_count": descriptor["node_count"],
                "centroid": descriptor["centroid"],
                "bounds": descriptor["bounds"],
                "path": descriptor["path"],
            }
        )
        region_payload = {
            "family": "multiscale-map-region",
            "scale": "fine",
            "cluster_id": descriptor["cluster_id"],
            "label": descriptor["label"],
            "node_count": descriptor["node_count"],
            "nodes": [
                {
                    "tmdb_id": row["tmdb_id"],
                    "display_title": row["display_title"],
                    "original_title": row["original_title"],
                    "script_bucket": row["script_bucket"],
                    "popularity": float(row.get("popularity", 0.0)),
                    "neighbor_count": row["neighbor_count"],
                    "x": row["x"],
                    "y": row["y"],
                }
                for row in descriptor["nodes"]
            ],
        }
        (output_dir / descriptor["path"]).write_text(
            json.dumps(region_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    overview_clusters = [
        cluster
        for cluster in sorted(
            overview_candidates,
            key=lambda cluster: (-cluster["node_count"], cluster["label"], cluster["cluster_id"]),
        )
        if cluster["node_count"] >= min_nodes_per_overview_cluster
    ]
    if not overview_clusters:
        overview_clusters = sorted(
            overview_candidates,
            key=lambda cluster: (-cluster["node_count"], cluster["label"], cluster["cluster_id"]),
        )[: min(250, len(overview_candidates))]

    overview_payload = {
        "family": "multiscale-map-overview",
        "scale": "coarse",
        "min_node_count": min_nodes_per_overview_cluster,
        "total_cluster_count": len(region_descriptors),
        "clusters": overview_clusters,
    }
    (output_dir / "overview.json").write_text(
        json.dumps(overview_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    manifest_payload = {
        "family": "multiscale-map",
        "overview": {
            "path": "overview.json",
            "scale": "coarse",
            "cluster_count": len(overview_clusters),
            "min_node_count": min_nodes_per_overview_cluster,
        },
        "region_count": len(region_descriptors),
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    summary = PackagingSummary(
        source_path=str(input_path),
        output_path=str(output_dir),
        summary_path=str(summary_path),
        written_records=len(rows),
        family="multiscale-map",
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"packaging complete family=multiscale-map written_records={len(rows)}")
    return summary_dict
