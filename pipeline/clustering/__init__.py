from __future__ import annotations

import json
import math
import re
from collections import defaultdict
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
class ClusteringSummary:
    layout_source_path: str
    neighbor_source_path: str
    output_path: str
    summary_path: str
    processed_records: int
    written_records: int
    constellation_count: int
    algorithm: str
    overview_similarity_floor: float
    max_nodes_per_constellation: int
    mutual_only: bool


@dataclass(frozen=True)
class LabelDescriptor:
    label: str
    phrase: tuple[str, ...] | None
    source: str


def _load_ndjson(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _bucket_key(script_bucket: str) -> str:
    return script_bucket.casefold().replace(" ", "-")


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


def _label_phrases(row: dict) -> list[tuple[str, ...]]:
    tokens = _label_tokens(row)
    phrases: list[tuple[str, ...]] = []
    for token in tokens:
        phrases.append((token,))
    for index in range(len(tokens) - 1):
        phrases.append((tokens[index], tokens[index + 1]))
    return phrases


def _representative_row(rows: list[dict]) -> dict:
    return sorted(
        rows,
        key=lambda row: (-row.get("neighbor_count", 0), -len(row["display_title"]), row["display_title"], row["tmdb_id"]),
    )[0]


def _derive_constellation_label_descriptor(rows: list[dict]) -> LabelDescriptor:
    phrase_counts: dict[tuple[str, ...], int] = {}
    for row in rows:
        seen = set()
        for phrase in _label_phrases(row):
            if phrase in seen:
                continue
            phrase_counts[phrase] = phrase_counts.get(phrase, 0) + 1
            seen.add(phrase)

    if phrase_counts:
        minimum_coverage = max(2, math.ceil(len(rows) * 0.14))
        candidates = [
            (phrase, count)
            for phrase, count in phrase_counts.items()
            if count >= minimum_coverage and not (len(phrase) == 1 and len(phrase[0]) <= 4 and count < math.ceil(len(rows) * 0.28))
        ]
        if candidates:
            sorted_candidates = sorted(
                candidates,
                key=lambda item: (
                    -len(item[0]),
                    -item[1],
                    -sum(len(token) for token in item[0]),
                    item[0],
                ),
            )
            best_phrase, best_count = sorted_candidates[0]
            if len(best_phrase) > 1:
                unigram_candidates = [(phrase, count) for phrase, count in candidates if len(phrase) == 1]
                if unigram_candidates:
                    best_unigram, unigram_count = sorted(
                        unigram_candidates,
                        key=lambda item: (-item[1], -len(item[0][0]), item[0]),
                    )[0]
                    if unigram_count >= math.ceil(len(rows) * 0.85) and unigram_count - best_count >= 2:
                        best_phrase = best_unigram
            return LabelDescriptor(
                label=" ".join(_format_label(token) for token in best_phrase),
                phrase=best_phrase,
                source="phrase",
            )

    representative = _representative_row(rows)["display_title"]
    return LabelDescriptor(label=representative, phrase=None, source="representative")


def _derive_constellation_label(rows: list[dict]) -> str:
    return _derive_constellation_label_descriptor(rows).label


def _simple_stem(token: str) -> str:
    if len(token) <= 4:
        return token
    if token.endswith("ies") and len(token) > 5:
        return token[:-3] + "y"
    for suffix in ("ers", "ing", "ies", "ied", "ed", "es", "er", "s"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)]
    return token


def _token_family_match(left: str, right: str) -> bool:
    if left == right:
        return True
    if _simple_stem(left) == _simple_stem(right):
        return True
    shorter, longer = sorted((left, right), key=len)
    if len(shorter) >= 4 and (longer.startswith(shorter) or shorter in longer):
        return True
    return False


def _row_matches_phrase(row: dict, phrase: tuple[str, ...]) -> bool:
    tokens = _label_tokens(row)
    if not tokens:
        return False
    if len(phrase) == 1:
        return any(_token_family_match(token, phrase[0]) for token in tokens)
    for index in range(len(tokens) - len(phrase) + 1):
        window = tokens[index : index + len(phrase)]
        if all(_token_family_match(token, expected) for token, expected in zip(window, phrase, strict=True)):
            return True
    return False


def _build_weighted_adjacency(
    neighbor_rows: list[dict],
    *,
    overview_similarity_floor: float,
    mutual_only: bool,
) -> dict[int, dict[int, float]]:
    outgoing: dict[int, dict[int, float]] = {}
    for row in neighbor_rows:
        edges: dict[int, float] = {}
        for neighbor in row.get("neighbors", []):
            similarity = float(neighbor["exact_similarity"])
            if similarity < overview_similarity_floor:
                continue
            edges[int(neighbor["tmdb_id"])] = similarity
        outgoing[int(row["tmdb_id"])] = edges

    weighted: dict[int, dict[int, float]] = {tmdb_id: {} for tmdb_id in outgoing}
    for tmdb_id, neighbors in outgoing.items():
        for neighbor_id, similarity in neighbors.items():
            reverse_similarity = outgoing.get(neighbor_id, {}).get(tmdb_id)
            if mutual_only and reverse_similarity is None:
                continue
            weight = similarity if reverse_similarity is None else min(similarity, reverse_similarity)
            weighted.setdefault(tmdb_id, {})[neighbor_id] = weight
            weighted.setdefault(neighbor_id, {})[tmdb_id] = weight

    return weighted


def _build_adjacency(
    neighbor_rows: list[dict],
    *,
    overview_similarity_floor: float,
    mutual_only: bool,
) -> dict[int, set[int]]:
    weighted = _build_weighted_adjacency(
        neighbor_rows,
        overview_similarity_floor=overview_similarity_floor,
        mutual_only=mutual_only,
    )
    return {tmdb_id: set(neighbors) for tmdb_id, neighbors in weighted.items()}


def _connected_components(node_ids: list[int], adjacency: dict[int, set[int]]) -> list[list[int]]:
    remaining = set(node_ids)
    components: list[list[int]] = []

    while remaining:
        start = min(remaining)
        stack = [start]
        component: list[int] = []
        remaining.remove(start)

        while stack:
            current = stack.pop()
            component.append(current)
            for neighbor in sorted(adjacency.get(current, set())):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    stack.append(neighbor)

        components.append(sorted(component))

    return components


def _build_component_adjacency(
    node_ids: list[int],
    weighted_adjacency: dict[int, dict[int, float]],
    *,
    minimum_weight: float,
) -> dict[int, set[int]]:
    active = set(node_ids)
    adjacency: dict[int, set[int]] = {tmdb_id: set() for tmdb_id in node_ids}
    for tmdb_id in node_ids:
        for neighbor_id, weight in weighted_adjacency.get(tmdb_id, {}).items():
            if neighbor_id not in active or weight < minimum_weight:
                continue
            adjacency[tmdb_id].add(neighbor_id)
    return adjacency


def _split_component(
    component: list[int],
    layout_by_tmdb_id: dict[int, dict],
    *,
    max_nodes_per_constellation: int,
) -> list[list[int]]:
    if len(component) <= max_nodes_per_constellation:
        return [component]

    ordered = sorted(component, key=lambda tmdb_id: (layout_by_tmdb_id[tmdb_id]["x"], layout_by_tmdb_id[tmdb_id]["y"], tmdb_id))
    left_seed = ordered[0]
    right_seed = ordered[-1]
    left_center = (
        float(layout_by_tmdb_id[left_seed]["x"]),
        float(layout_by_tmdb_id[left_seed]["y"]),
    )
    right_center = (
        float(layout_by_tmdb_id[right_seed]["x"]),
        float(layout_by_tmdb_id[right_seed]["y"]),
    )

    left: list[int] = []
    right: list[int] = []
    for tmdb_id in ordered:
        row = layout_by_tmdb_id[tmdb_id]
        point = (float(row["x"]), float(row["y"]))
        left_distance = math.dist(point, left_center)
        right_distance = math.dist(point, right_center)
        if left_distance < right_distance or (left_distance == right_distance and tmdb_id < right_seed):
            left.append(tmdb_id)
        else:
            right.append(tmdb_id)

    if not left or not right:
        midpoint = len(ordered) // 2
        left = ordered[:midpoint]
        right = ordered[midpoint:]

    return _split_component(left, layout_by_tmdb_id, max_nodes_per_constellation=max_nodes_per_constellation) + _split_component(
        right,
        layout_by_tmdb_id,
        max_nodes_per_constellation=max_nodes_per_constellation,
    )


def _prune_low_support_nodes(
    component: list[int],
    weighted_adjacency: dict[int, dict[int, float]],
    *,
    min_degree: int,
    min_average_weight: float,
) -> tuple[list[int], list[int]]:
    active = set(component)
    removed: list[int] = []

    while True:
        next_removed: list[int] = []
        for tmdb_id in sorted(active):
            neighbors = [weight for neighbor_id, weight in weighted_adjacency.get(tmdb_id, {}).items() if neighbor_id in active]
            if not neighbors:
                next_removed.append(tmdb_id)
                continue
            degree = len(neighbors)
            average_weight = sum(neighbors) / degree
            if degree < min_degree and average_weight < min_average_weight:
                next_removed.append(tmdb_id)

        if not next_removed:
            break
        for tmdb_id in next_removed:
            active.remove(tmdb_id)
        removed.extend(next_removed)

    return sorted(active), sorted(removed)


def _refine_component(
    component: list[int],
    layout_by_tmdb_id: dict[int, dict],
    weighted_adjacency: dict[int, dict[int, float]],
    *,
    max_nodes_per_constellation: int,
) -> list[list[int]]:
    if len(component) <= 1:
        return [component]

    rows = [layout_by_tmdb_id[tmdb_id] for tmdb_id in component]
    label_descriptor = _derive_constellation_label_descriptor(rows)
    kept = list(component)
    detached: list[int] = []

    if label_descriptor.source == "phrase" and label_descriptor.phrase and len(component) >= 4:
        matching = [tmdb_id for tmdb_id in component if _row_matches_phrase(layout_by_tmdb_id[tmdb_id], label_descriptor.phrase)]
        non_matching = [tmdb_id for tmdb_id in component if tmdb_id not in set(matching)]
        if matching and non_matching:
            kept = matching
            detached.extend(non_matching)

    if label_descriptor.source == "phrase" and label_descriptor.phrase and len(label_descriptor.phrase) == 1 and len(kept) >= 8:
        pruned_kept, pruned_removed = _prune_low_support_nodes(
            kept,
            weighted_adjacency,
            min_degree=2,
            min_average_weight=0.68,
        )
        if pruned_kept:
            kept = pruned_kept
            detached.extend(pruned_removed)

    if label_descriptor.source == "representative" and len(kept) >= 5 and not detached:
        stronger_adjacency = _build_component_adjacency(kept, weighted_adjacency, minimum_weight=0.6)
        stronger_components = _connected_components(sorted(kept), stronger_adjacency)
        if len(stronger_components) > 1:
            refined: list[list[int]] = []
            for subcomponent in stronger_components:
                refined.extend(
                    _refine_component(
                        subcomponent,
                        layout_by_tmdb_id,
                        weighted_adjacency,
                        max_nodes_per_constellation=max_nodes_per_constellation,
                    )
                )
            return refined

    if len(kept) == len(component) and not detached:
        return _split_component(
            component,
            layout_by_tmdb_id,
            max_nodes_per_constellation=max_nodes_per_constellation,
        )

    refined: list[list[int]] = []
    kept_components = _connected_components(sorted(kept), {tmdb_id: set(weighted_adjacency.get(tmdb_id, {})) for tmdb_id in kept}) if kept else []
    detached_components = _connected_components(sorted(detached), {tmdb_id: set(weighted_adjacency.get(tmdb_id, {})) for tmdb_id in detached}) if detached else []

    for subcomponent in kept_components + detached_components:
        refined.extend(
            _refine_component(
                subcomponent,
                layout_by_tmdb_id,
                weighted_adjacency,
                max_nodes_per_constellation=max_nodes_per_constellation,
            )
        )
    return refined


def run_clustering_stage(
    *,
    layout_input_path: Path,
    neighbor_input_path: Path,
    output_path: Path,
    summary_path: Path,
    overview_similarity_floor: float = 0.55,
    max_nodes_per_constellation: int = 800,
    mutual_only: bool = True,
) -> dict:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    layout_rows = _load_ndjson(layout_input_path)
    neighbor_rows = _load_ndjson(neighbor_input_path)
    layout_by_tmdb_id = {int(row["tmdb_id"]): row for row in layout_rows}
    neighbor_by_tmdb_id = {int(row["tmdb_id"]): row for row in neighbor_rows}
    weighted_adjacency = _build_weighted_adjacency(
        neighbor_rows,
        overview_similarity_floor=overview_similarity_floor,
        mutual_only=mutual_only,
    )

    adjacency = _build_adjacency(
        neighbor_rows,
        overview_similarity_floor=overview_similarity_floor,
        mutual_only=mutual_only,
    )

    rows_by_script_bucket: dict[str, list[int]] = defaultdict(list)
    for row in layout_rows:
        rows_by_script_bucket[row["script_bucket"]].append(int(row["tmdb_id"]))

    assignments: list[dict] = []
    for script_bucket, tmdb_ids in sorted(rows_by_script_bucket.items(), key=lambda item: item[0]):
        components = _connected_components(sorted(tmdb_ids), adjacency)
        constellations: list[list[int]] = []
        for component in components:
            constellations.extend(
                _refine_component(
                    component,
                    layout_by_tmdb_id,
                    weighted_adjacency,
                    max_nodes_per_constellation=max_nodes_per_constellation,
                )
            )

        bucket_key = _bucket_key(script_bucket)
        sorted_constellations = sorted(
            constellations,
            key=lambda constellation: (
                round(sum(float(layout_by_tmdb_id[tmdb_id]["x"]) for tmdb_id in constellation) / len(constellation), 6),
                round(sum(float(layout_by_tmdb_id[tmdb_id]["y"]) for tmdb_id in constellation) / len(constellation), 6),
                constellation[0],
            ),
        )

        for index, constellation in enumerate(sorted_constellations, start=1):
            cluster_id = f"{bucket_key}-{index:03d}"
            cluster_rows = [layout_by_tmdb_id[tmdb_id] | {"neighbor_count": neighbor_by_tmdb_id.get(tmdb_id, {}).get("neighbors") and len(neighbor_by_tmdb_id[tmdb_id]["neighbors"]) or layout_by_tmdb_id[tmdb_id].get("neighbor_count", 0)} for tmdb_id in constellation]
            cluster_label = _derive_constellation_label(cluster_rows)
            for tmdb_id in sorted(constellation):
                base_row = dict(layout_by_tmdb_id[tmdb_id])
                base_row["cluster_id"] = cluster_id
                base_row["cluster_label"] = cluster_label
                assignments.append(base_row)

    assignments.sort(key=lambda row: row["tmdb_id"])
    with output_path.open("w", encoding="utf-8") as sink:
        for row in assignments:
            sink.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    summary = ClusteringSummary(
        layout_source_path=str(layout_input_path),
        neighbor_source_path=str(neighbor_input_path),
        output_path=str(output_path),
        summary_path=str(summary_path),
        processed_records=len(layout_rows),
        written_records=len(assignments),
        constellation_count=len({row["cluster_id"] for row in assignments}),
        algorithm="mutual-neighbor-components",
        overview_similarity_floor=overview_similarity_floor,
        max_nodes_per_constellation=max_nodes_per_constellation,
        mutual_only=mutual_only,
    )
    summary_dict = asdict(summary)
    summary_path.write_text(json.dumps(summary_dict, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "clustering stage complete "
        f"processed_records={len(layout_rows)} written_records={len(assignments)} "
        f"constellation_count={summary.constellation_count} overview_similarity_floor={overview_similarity_floor}"
    )
    return summary_dict
