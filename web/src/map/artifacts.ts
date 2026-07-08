import { buildArtifactUrl } from "../config";
import type {
  AtlasManifestPayload,
  AtlasOverviewCluster,
  AtlasOverviewPayload,
  AtlasRegionManifestEntry,
  AtlasRegionPayload,
  AtlasRegionShardPayload,
} from "./types";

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

const regionShardCache = new Map<string, Promise<AtlasRegionShardPayload>>();

export function loadAtlasManifest(fetcher: Fetcher, input = "multiscale-map/manifest.json"): Promise<AtlasManifestPayload> {
  return readJson<AtlasManifestPayload>(fetcher, buildArtifactUrl(input));
}

export function loadAtlasOverview(
  fetcher: Fetcher,
  manifest: AtlasManifestPayload,
  basePath = "multiscale-map",
): Promise<AtlasOverviewPayload> {
  return readJson<AtlasOverviewPayload>(fetcher, buildArtifactUrl(`${basePath}/${manifest.overview.path}`));
}

export function loadAtlasRegion(
  fetcher: Fetcher,
  regionRef: Pick<AtlasRegionManifestEntry, "shard_path" | "entry_key"> | Pick<AtlasOverviewCluster, "shard_path" | "entry_key">,
  basePath = "multiscale-map",
): Promise<AtlasRegionPayload> {
  const cacheKey = `${basePath}::${regionRef.shard_path}`;
  const cachedShard = regionShardCache.get(cacheKey);
  const shardPromise =
    cachedShard ?? readJson<AtlasRegionShardPayload>(fetcher, buildArtifactUrl(`${basePath}/${regionRef.shard_path}`));
  if (!cachedShard) {
    regionShardCache.set(cacheKey, shardPromise);
  }

  return shardPromise.then((shard) => {
    const payload = shard.entries[regionRef.entry_key];
    if (!payload) {
      throw new Error(`Failed to load atlas region ${regionRef.entry_key}`);
    }
    return payload;
  });
}
