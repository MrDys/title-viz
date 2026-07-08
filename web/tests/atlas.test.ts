import test from "node:test";
import assert from "node:assert/strict";

import { loadAtlasManifest, loadAtlasOverview, loadAtlasRegion } from "../src/map/artifacts";
import { ensureRegionForTmdbId } from "../src/map/model";
import { applyAtlasRegionLoaded, applyAtlasReady, createInitialAppState, startAtlasRegionLoad } from "../src/app/state";
import type { AtlasManifestPayload, AtlasOverviewPayload, AtlasRegionPayload } from "../src/map/types";

const manifest: AtlasManifestPayload = {
  family: "multiscale-map",
  overview: { path: "overview.json", scale: "coarse" },
  region_shards: {
    shard_count: 1,
    regions_per_shard: 128,
    shard_key_width: 3,
    shard_path_template: "region-shards/{shard_key}.json",
  },
  regions: [
    { cluster_id: "dracula-001", label: "Dracula", node_count: 2, shard_path: "region-shards/000.json", entry_key: "dracula-001" },
    { cluster_id: "nosferatu-001", label: "Nosferatu", node_count: 1, shard_path: "region-shards/000.json", entry_key: "nosferatu-001" },
  ],
};

const overview: AtlasOverviewPayload = {
  family: "multiscale-map-overview",
  scale: "coarse",
  clusters: [
    {
      cluster_id: "dracula-001",
      label: "Dracula",
      node_count: 2,
      centroid: { x: 0, y: 0 },
      bounds: { min_x: -1, max_x: 1, min_y: -1, max_y: 1 },
      shard_path: "region-shards/000.json",
      entry_key: "dracula-001",
    },
  ],
};

test("atlas loaders parse manifest, overview, and region payloads", async () => {
  const regionPayload: AtlasRegionPayload = {
    family: "multiscale-map-region",
    scale: "fine",
    cluster_id: "dracula-001",
    label: "Dracula",
    node_count: 1,
    nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", popularity: 88.1, neighbor_count: 2, x: 1, y: 2 }],
  };

  const fetcher = async (input: string) => ({
    ok: true,
    async json() {
      if (input.endsWith("manifest.json")) return manifest;
      if (input.endsWith("overview.json")) return overview;
      return {
        family: "multiscale-map-region-shard",
        shard_key: "000",
        entry_count: 1,
        entries: {
          "dracula-001": regionPayload,
        },
      };
    },
  });

  const loadedManifest = await loadAtlasManifest(fetcher);
  const loadedOverview = await loadAtlasOverview(fetcher, loadedManifest);
  const loadedRegion = await loadAtlasRegion(fetcher, {
    shard_path: "region-shards/001.json",
    entry_key: "dracula-001",
  });

  assert.equal(loadedManifest.family, "multiscale-map");
  assert.equal(loadedOverview.scale, "coarse");
  assert.equal(loadedRegion.cluster_id, "dracula-001");
});

test("ensureRegionForTmdbId progressively loads atlas regions until it finds the requested title", async () => {
  const fetchCalls: string[] = [];
  const fetcher = async (input: string) => {
    fetchCalls.push(input);
    return {
      ok: true,
      async json() {
        if (input.endsWith("region-shards/000.json")) {
          return {
            family: "multiscale-map-region-shard",
            shard_key: "000",
            entry_count: 2,
            entries: {
              "dracula-001": {
                family: "multiscale-map-region",
                scale: "fine",
                cluster_id: "dracula-001",
                label: "Dracula",
                node_count: 1,
                nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", popularity: 88.1, neighbor_count: 2, x: 1, y: 2 }],
              },
              "nosferatu-001": {
                family: "multiscale-map-region",
                scale: "fine",
                cluster_id: "nosferatu-001",
                label: "Nosferatu",
                node_count: 1,
                nodes: [{ tmdb_id: 7, display_title: "Nosferatu", original_title: "Nosferatu", script_bucket: "Latin", popularity: 6.0, neighbor_count: 1, x: 3, y: 4 }],
              },
            },
          };
        }
        throw new Error(`unexpected path: ${input}`);
      },
    };
  };

  const result = await ensureRegionForTmdbId(fetcher, manifest, {}, 7);

  assert.equal(result.region?.cluster_id, "nosferatu-001");
  assert.deepEqual(Object.keys(result.loadedRegions), ["dracula-001", "nosferatu-001"]);
  assert.equal(fetchCalls.length, 1);
});

test("atlas state preserves the current cluster while another region is loading", () => {
  const readyState = applyAtlasReady(createInitialAppState(), manifest, overview);
  const withRegion = applyAtlasRegionLoaded(
    readyState,
    {
      family: "multiscale-map-region",
      scale: "fine",
      cluster_id: "dracula-001",
      label: "Dracula",
      node_count: 1,
      nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", popularity: 88.1, neighbor_count: 2, x: 1, y: 2 }],
    },
    "dracula-001",
  );

  const loadingNext = startAtlasRegionLoad(withRegion, "nosferatu-001");
  assert.equal(loadingNext.selectedClusterId, "dracula-001");
  assert.equal(loadingNext.pendingClusterId, "nosferatu-001");
  assert.equal(loadingNext.status, "loading-region");
});
