import { buildArtifactUrl } from "../config";
import type { ExactNeighborhoodManifest, ExactNeighborhoodPayload, ExactNeighborhoodShardPayload } from "./types";

type JsonResponse<T> = {
  ok: boolean;
  json: () => Promise<T>;
};

type Fetcher = (input: string) => Promise<JsonResponse<unknown>>;

async function readJson<T>(fetcher: Fetcher, input: string): Promise<T> {
  const response = await fetcher(input);
  if (!response.ok) {
    throw new Error(`Failed to load ${input}`);
  }
  return (await response.json()) as T;
}

const manifestCache = new Map<string, Promise<ExactNeighborhoodManifest>>();
const shardCache = new Map<string, Promise<ExactNeighborhoodShardPayload>>();

function loadManifest(fetcher: Fetcher, basePath: string): Promise<ExactNeighborhoodManifest> {
  const cacheKey = `${basePath}::manifest`;
  const existing = manifestCache.get(cacheKey);
  if (existing) {
    return existing;
  }

  const next = readJson<ExactNeighborhoodManifest>(fetcher, buildArtifactUrl(`${basePath}/manifest.json`));
  manifestCache.set(cacheKey, next);
  return next;
}

function buildShardPath(manifest: ExactNeighborhoodManifest, tmdbId: number): string {
  const shardKey = (tmdbId % manifest.shard_count).toString(16).padStart(manifest.shard_key_width, "0");
  return manifest.shard_path_template.replace("{shard_key}", shardKey);
}

export async function loadExactNeighborhood(
  fetcher: Fetcher,
  tmdbId: number,
  basePath = "exact-neighborhood",
): Promise<ExactNeighborhoodPayload> {
  const manifest = await loadManifest(fetcher, basePath);
  const shardPath = buildShardPath(manifest, tmdbId);
  const shardCacheKey = `${basePath}::${shardPath}`;
  const cachedShard = shardCache.get(shardCacheKey);
  const shardPromise =
    cachedShard ?? readJson<ExactNeighborhoodShardPayload>(fetcher, buildArtifactUrl(`${basePath}/${shardPath}`));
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
