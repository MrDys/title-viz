"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.loadExactNeighborhood = loadExactNeighborhood;
const config_1 = require("../config");
async function readJson(fetcher, input) {
    const response = await fetcher(input);
    if (!response.ok) {
        throw new Error(`Failed to load ${input}`);
    }
    return (await response.json());
}
function loadExactNeighborhood(fetcher, tmdbId, basePath = "exact-neighborhood") {
    return readJson(fetcher, (0, config_1.buildArtifactUrl)(`${basePath}/${tmdbId}.json`));
}
