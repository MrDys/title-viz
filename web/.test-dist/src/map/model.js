"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.findLoadedRegionForTmdbId = findLoadedRegionForTmdbId;
exports.ensureRegionForTmdbId = ensureRegionForTmdbId;
const artifacts_1 = require("./artifacts");
function findLoadedRegionForTmdbId(atlasRegions, tmdbId) {
    for (const region of Object.values(atlasRegions)) {
        if (region.nodes.some((node) => node.tmdb_id === tmdbId)) {
            return region;
        }
    }
    return null;
}
async function ensureRegionForTmdbId(fetcher, manifest, atlasRegions, tmdbId) {
    const existing = findLoadedRegionForTmdbId(atlasRegions, tmdbId);
    if (existing) {
        return { region: existing, loadedRegions: atlasRegions };
    }
    const loadedRegions = { ...atlasRegions };
    for (const regionEntry of manifest.regions ?? []) {
        if (loadedRegions[regionEntry.cluster_id]) {
            continue;
        }
        const region = await (0, artifacts_1.loadAtlasRegion)(fetcher, regionEntry);
        loadedRegions[region.cluster_id] = region;
        if (region.nodes.some((node) => node.tmdb_id === tmdbId)) {
            return { region, loadedRegions };
        }
    }
    return { region: null, loadedRegions };
}
