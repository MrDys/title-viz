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
    regions: [
        { cluster_id: "latin-001", label: "Latin", node_count: 2, path: "regions/latin-001.json" },
        { cluster_id: "katakana-001", label: "Katakana", node_count: 1, path: "regions/katakana-001.json" },
    ],
};
const overview = {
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
(0, node_test_1.default)("atlas loaders parse manifest, overview, and region payloads", async () => {
    const regionPayload = {
        family: "multiscale-map-region",
        scale: "fine",
        cluster_id: "latin-001",
        label: "Latin",
        node_count: 1,
        nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", neighbor_count: 2, x: 1, y: 2 }],
    };
    const fetcher = async (input) => ({
        ok: true,
        async json() {
            if (input.endsWith("manifest.json"))
                return manifest;
            if (input.endsWith("overview.json"))
                return overview;
            return regionPayload;
        },
    });
    const loadedManifest = await (0, artifacts_1.loadAtlasManifest)(fetcher);
    const loadedOverview = await (0, artifacts_1.loadAtlasOverview)(fetcher, loadedManifest);
    const loadedRegion = await (0, artifacts_1.loadAtlasRegion)(fetcher, "regions/latin-001.json");
    strict_1.default.equal(loadedManifest.family, "multiscale-map");
    strict_1.default.equal(loadedOverview.scale, "coarse");
    strict_1.default.equal(loadedRegion.cluster_id, "latin-001");
});
(0, node_test_1.default)("ensureRegionForTmdbId progressively loads atlas regions until it finds the requested title", async () => {
    const fetchCalls = [];
    const fetcher = async (input) => {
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
                    };
                }
                return {
                    family: "multiscale-map-region",
                    scale: "fine",
                    cluster_id: "katakana-001",
                    label: "Katakana",
                    node_count: 1,
                    nodes: [{ tmdb_id: 7, display_title: "ドラキュラ", original_title: "ドラキュラ", script_bucket: "Katakana", neighbor_count: 1, x: 3, y: 4 }],
                };
            },
        };
    };
    const result = await (0, model_1.ensureRegionForTmdbId)(fetcher, manifest, {}, 7);
    strict_1.default.equal(result.region?.cluster_id, "katakana-001");
    strict_1.default.deepEqual(Object.keys(result.loadedRegions), ["latin-001", "katakana-001"]);
    strict_1.default.equal(fetchCalls.length, 2);
});
(0, node_test_1.default)("atlas state preserves the current cluster while another region is loading", () => {
    const readyState = (0, state_1.applyAtlasReady)((0, state_1.createInitialAppState)(), manifest, overview);
    const withRegion = (0, state_1.applyAtlasRegionLoaded)(readyState, {
        family: "multiscale-map-region",
        scale: "fine",
        cluster_id: "latin-001",
        label: "Latin",
        node_count: 1,
        nodes: [{ tmdb_id: 1, display_title: "Dracula", original_title: "Dracula", script_bucket: "Latin", neighbor_count: 2, x: 1, y: 2 }],
    }, "latin-001");
    const loadingNext = (0, state_1.startAtlasRegionLoad)(withRegion, "katakana-001");
    strict_1.default.equal(loadingNext.selectedClusterId, "latin-001");
    strict_1.default.equal(loadingNext.pendingClusterId, "katakana-001");
    strict_1.default.equal(loadingNext.status, "loading-region");
});
