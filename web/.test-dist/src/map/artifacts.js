"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.loadAtlasManifest = loadAtlasManifest;
exports.loadAtlasOverview = loadAtlasOverview;
exports.loadAtlasRegion = loadAtlasRegion;
const config_1 = require("../config");
async function readJson(fetcher, input) {
    const response = await fetcher(input);
    if (!response.ok) {
        throw new Error(`Failed to load ${input}`);
    }
    return (await response.json());
}
function loadAtlasManifest(fetcher, input = "multiscale-map/manifest.json") {
    return readJson(fetcher, (0, config_1.buildArtifactUrl)(input));
}
function loadAtlasOverview(fetcher, manifest, basePath = "multiscale-map") {
    return readJson(fetcher, (0, config_1.buildArtifactUrl)(`${basePath}/${manifest.overview.path}`));
}
function loadAtlasRegion(fetcher, regionPath, basePath = "multiscale-map") {
    return readJson(fetcher, (0, config_1.buildArtifactUrl)(`${basePath}/${regionPath}`));
}
