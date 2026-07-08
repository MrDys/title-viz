import test from "node:test";
import assert from "node:assert/strict";

import { applyNeighborhoodLoaded, createInitialAppState, startNeighborhoodLoad } from "../src/app/state";
import { loadExactNeighborhood } from "../src/neighborhood/artifacts";
import type { ExactNeighborhoodPayload } from "../src/neighborhood/types";

test("loadExactNeighborhood parses browser artifact payload", async () => {
  const expected: ExactNeighborhoodPayload = {
    tmdb_id: 11,
    display_title: "Star Wars",
    original_title: "Star Wars",
    script_bucket: "Latin",
    similarity_semantics: "title-text-resemblance",
    top_k: 10,
    similarity_floor: 0.2,
    neighbors: [],
  };

  const manifest = {
    family: "exact-neighborhood-sharded",
    shard_strategy: "tmdb-id-modulo",
    shard_count: 512,
    shard_key_width: 3,
    shard_path_template: "shards/{shard_key}.json",
  } as const;

  const payload = await loadExactNeighborhood(async (input) => ({
    ok: true,
    json: async () => {
      if (input.includes("manifest.json")) {
        return manifest;
      }
      assert.equal(/shards\/00b\.json$/.test(input), true);
      return {
        shard_key: "00b",
        entry_count: 1,
        entries: {
          "11": expected,
        },
      };
    },
  }) as never, 11);

  assert.deepEqual(payload, expected);
});

test("state preserves current neighborhood while loading a new one", () => {
  const current: ExactNeighborhoodPayload = {
    tmdb_id: 11,
    display_title: "Star Wars",
    original_title: "Star Wars",
    script_bucket: "Latin",
    similarity_semantics: "title-text-resemblance",
    top_k: 10,
    similarity_floor: 0.2,
    neighbors: [],
  };

  const next = startNeighborhoodLoad({
    ...createInitialAppState(),
    selectedNeighborhood: current,
  }, 8773);

  assert.equal(next.selectedNeighborhood?.tmdb_id, 11);
  assert.equal(next.pendingNeighborhoodId, 8773);
  assert.equal(next.status, "loading-neighborhood");
});

test("state surfaces sparse neighborhoods without treating them as errors", () => {
  const next = applyNeighborhoodLoaded(
    createInitialAppState(),
    {
      tmdb_id: 2,
      display_title: "Ariel",
      original_title: "Ariel",
      script_bucket: "Latin",
      similarity_semantics: "title-text-resemblance",
      top_k: 10,
      similarity_floor: 0.2,
      neighbors: [],
    },
  );

  assert.equal(next.status, "empty-neighborhood");
  assert.equal(next.selectedNeighborhood?.tmdb_id, 2);
});
