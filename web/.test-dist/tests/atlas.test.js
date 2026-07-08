"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const node_test_1 = __importDefault(require("node:test"));
const strict_1 = __importDefault(require("node:assert/strict"));
const artifacts_1 = require("../src/map/artifacts");
const model_1 = require("../src/map/model");
const state_1 = require("../src/app/state");
const manifest = {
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
const overview = {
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
(0, node_test_1.default)("atlas loaders parse manifest, overview, and region payloads", async () => {
    const regionPayload = {
        family: "multiscale-map-region",
        scale: "fine",
        cluster_id: "dracula-001",
        label: "Dracula",
        node_count: 1,
        nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", popularity: 88.1, neighbor_count: 2, x: 1, y: 2 }],
    };
    const fetcher = async (input) => ({
        ok: true,
        async json() {
            if (input.endsWith("manifest.json"))
                return manifest;
            if (input.endsWith("overview.json"))
                return overview;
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
    const loadedManifest = await (0, artifacts_1.loadAtlasManifest)(fetcher);
    const loadedOverview = await (0, artifacts_1.loadAtlasOverview)(fetcher, loadedManifest);
    const loadedRegion = await (0, artifacts_1.loadAtlasRegion)(fetcher, {
        shard_path: "region-shards/001.json",
        entry_key: "dracula-001",
    });
    strict_1.default.equal(loadedManifest.family, "multiscale-map");
    strict_1.default.equal(loadedOverview.scale, "coarse");
    strict_1.default.equal(loadedRegion.cluster_id, "dracula-001");
});
(0, node_test_1.default)("ensureRegionForTmdbId progressively loads atlas regions until it finds the requested title", async () => {
    const fetchCalls = [];
    const fetcher = async (input) => {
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
    const result = await (0, model_1.ensureRegionForTmdbId)(fetcher, manifest, {}, 7);
    strict_1.default.equal(result.region?.cluster_id, "nosferatu-001");
    strict_1.default.deepEqual(Object.keys(result.loadedRegions), ["dracula-001", "nosferatu-001"]);
    strict_1.default.equal(fetchCalls.length, 1);
});
(0, node_test_1.default)("atlas state preserves the current cluster while another region is loading", () => {
    const readyState = (0, state_1.applyAtlasReady)((0, state_1.createInitialAppState)(), manifest, overview);
    const withRegion = (0, state_1.applyAtlasRegionLoaded)(readyState, {
        family: "multiscale-map-region",
        scale: "fine",
        cluster_id: "dracula-001",
        label: "Dracula",
        node_count: 1,
        nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", popularity: 88.1, neighbor_count: 2, x: 1, y: 2 }],
    }, "dracula-001");
    const loadingNext = (0, state_1.startAtlasRegionLoad)(withRegion, "nosferatu-001");
    strict_1.default.equal(loadingNext.selectedClusterId, "dracula-001");
    strict_1.default.equal(loadingNext.pendingClusterId, "nosferatu-001");
    strict_1.default.equal(loadingNext.status, "loading-region");
});
