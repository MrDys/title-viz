import test from "node:test";
import assert from "node:assert/strict";

import { applyNeighborhoodLoaded, createInitialAppState, startNeighborhoodLoad } from "../src/app/state";
import { loadExactNeighborhood } from "../src/search/artifacts";
import type { ExactNeighborhoodPayload } from "../src/search/types";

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

  const payload = await loadExactNeighborhood(async () => ({
    ok: true,
    json: async () => expected,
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
