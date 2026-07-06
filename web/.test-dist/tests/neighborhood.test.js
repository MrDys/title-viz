"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const node_test_1 = __importDefault(require("node:test"));
const strict_1 = __importDefault(require("node:assert/strict"));
const state_1 = require("../src/app/state");
const artifacts_1 = require("../src/search/artifacts");
(0, node_test_1.default)("loadExactNeighborhood parses browser artifact payload", async () => {
    const expected = {
        tmdb_id: 11,
        display_title: "Star Wars",
        original_title: "Star Wars",
        script_bucket: "Latin",
        similarity_semantics: "title-text-resemblance",
        top_k: 10,
        similarity_floor: 0.2,
        neighbors: [],
    };
    const payload = await (0, artifacts_1.loadExactNeighborhood)(async () => ({
        ok: true,
        json: async () => expected,
    }), 11);
    strict_1.default.deepEqual(payload, expected);
});
(0, node_test_1.default)("state preserves current neighborhood while loading a new one", () => {
    const current = {
        tmdb_id: 11,
        display_title: "Star Wars",
        original_title: "Star Wars",
        script_bucket: "Latin",
        similarity_semantics: "title-text-resemblance",
        top_k: 10,
        similarity_floor: 0.2,
        neighbors: [],
    };
    const next = (0, state_1.startNeighborhoodLoad)({
        ...(0, state_1.createInitialAppState)(),
        selectedNeighborhood: current,
    }, 8773);
    strict_1.default.equal(next.selectedNeighborhood?.tmdb_id, 11);
    strict_1.default.equal(next.pendingNeighborhoodId, 8773);
    strict_1.default.equal(next.status, "loading-neighborhood");
});
(0, node_test_1.default)("state surfaces sparse neighborhoods without treating them as errors", () => {
    const next = (0, state_1.applyNeighborhoodLoaded)((0, state_1.createInitialAppState)(), {
        tmdb_id: 2,
        display_title: "Ariel",
        original_title: "Ariel",
        script_bucket: "Latin",
        similarity_semantics: "title-text-resemblance",
        top_k: 10,
        similarity_floor: 0.2,
        neighbors: [],
    });
    strict_1.default.equal(next.status, "empty-neighborhood");
    strict_1.default.equal(next.selectedNeighborhood?.tmdb_id, 2);
});
