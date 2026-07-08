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
const manifestCache = new Map();
const shardCache = new Map();
function loadManifest(fetcher, basePath) {
    const cacheKey = `${basePath}::manifest`;
    const existing = manifestCache.get(cacheKey);
    if (existing) {
        return existing;
    }
    const next = readJson(fetcher, (0, config_1.buildArtifactUrl)(`${basePath}/manifest.json`));
    manifestCache.set(cacheKey, next);
    return next;
}
function buildShardPath(manifest, tmdbId) {
    const shardKey = (tmdbId % manifest.shard_count).toString(16).padStart(manifest.shard_key_width, "0");
    return manifest.shard_path_template.replace("{shard_key}", shardKey);
}
async function loadExactNeighborhood(fetcher, tmdbId, basePath = "exact-neighborhood") {
    const manifest = await loadManifest(fetcher, basePath);
    const shardPath = buildShardPath(manifest, tmdbId);
    const shardCacheKey = `${basePath}::${shardPath}`;
    const cachedShard = shardCache.get(shardCacheKey);
    const shardPromise = cachedShard ?? readJson(fetcher, (0, config_1.buildArtifactUrl)(`${basePath}/${shardPath}`));
    if (!cachedShard) {
        shardCache.set(shardCacheKey, shardPromise);
    }
    const shard = await shardPromise;
    const payload = shard.entries[String(tmdbId)];
    if (!payload) {
        throw new Error(`Failed to load neighborhood ${tmdbId}`);
    }
    return payload;
}
