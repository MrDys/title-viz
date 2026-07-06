import test from "node:test";
import assert from "node:assert/strict";

import { loadAtlasManifest, loadAtlasOverview, loadAtlasRegion } from "../src/map/artifacts";
import { ensureRegionForTmdbId } from "../src/map/model";
import { applyAtlasRegionLoaded, applyAtlasReady, createInitialAppState, startAtlasRegionLoad } from "../src/app/state";
import type { AtlasManifestPayload, AtlasOverviewPayload, AtlasRegionPayload } from "../src/map/types";

const manifest: AtlasManifestPayload = {
  family: "multiscale-map",
  overview: { path: "overview.json", scale: "coarse" },
  regions: [
    { cluster_id: "latin-001", label: "Latin", node_count: 2, path: "regions/latin-001.json" },
    { cluster_id: "katakana-001", label: "Katakana", node_count: 1, path: "regions/katakana-001.json" },
  ],
};

const overview: AtlasOverviewPayload = {
  family: "multiscale-map-overview",
  scale: "coarse",
  clusters: [
    {
      cluster_id: "latin-001",
      label: "Latin",
      node_count: 2,
      centroid: { x: 0, y: 0 },
      bounds: { min_x: -1, max_x: 1, min_y: -1, max_y: 1 },
      path: "regions/latin-001.json",
    },
  ],
};

test("atlas loaders parse manifest, overview, and region payloads", async () => {
  const regionPayload: AtlasRegionPayload = {
    family: "multiscale-map-region",
    scale: "fine",
    cluster_id: "latin-001",
    label: "Latin",
    node_count: 1,
    nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", neighbor_count: 2, x: 1, y: 2 }],
  };

  const fetcher = async (input: string) => ({
    ok: true,
    async json() {
      if (input.endsWith("manifest.json")) return manifest;
      if (input.endsWith("overview.json")) return overview;
      return regionPayload;
    },
  });

  const loadedManifest = await loadAtlasManifest(fetcher);
  const loadedOverview = await loadAtlasOverview(fetcher, loadedManifest);
  const loadedRegion = await loadAtlasRegion(fetcher, "regions/latin-001.json");

  assert.equal(loadedManifest.family, "multiscale-map");
  assert.equal(loadedOverview.scale, "coarse");
  assert.equal(loadedRegion.cluster_id, "latin-001");
});

test("ensureRegionForTmdbId progressively loads atlas regions until it finds the requested title", async () => {
  const fetchCalls: string[] = [];
  const fetcher = async (input: string) => {
    fetchCalls.push(input);
    return {
      ok: true,
      async json() {
        if (input.endsWith("latin-001.json")) {
          return {
            family: "multiscale-map-region",
            scale: "fine",
            cluster_id: "latin-001",
            label: "Latin",
            node_count: 1,
            nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", neighbor_count: 2, x: 1, y: 2 }],
          } satisfies AtlasRegionPayload;
        }
        return {
          family: "multiscale-map-region",
          scale: "fine",
          cluster_id: "katakana-001",
          label: "Katakana",
          node_count: 1,
          nodes: [{ tmdb_id: 7, display_title: "ドラキュラ", original_title: "ドラキュラ", script_bucket: "Katakana", neighbor_count: 1, x: 3, y: 4 }],
        } satisfies AtlasRegionPayload;
      },
    };
  };

  const result = await ensureRegionForTmdbId(fetcher, manifest, {}, 7);

  assert.equal(result.region?.cluster_id, "katakana-001");
  assert.deepEqual(Object.keys(result.loadedRegions), ["latin-001", "katakana-001"]);
  assert.equal(fetchCalls.length, 2);
});

test("atlas state preserves the current cluster while another region is loading", () => {
  const readyState = applyAtlasReady(createInitialAppState(), manifest, overview);
  const withRegion = applyAtlasRegionLoaded(
    readyState,
    {
      family: "multiscale-map-region",
      scale: "fine",
      cluster_id: "latin-001",
      label: "Latin",
      node_count: 1,
      nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", neighbor_count: 2, x: 1, y: 2 }],
    },
    "latin-001",
  );

  const loadingNext = startAtlasRegionLoad(withRegion, "katakana-001");
  assert.equal(loadingNext.selectedClusterId, "latin-001");
  assert.equal(loadingNext.pendingClusterId, "katakana-001");
  assert.equal(loadingNext.status, "loading-region");
});
