import { buildArtifactUrl } from "../config";
import type { AtlasManifestPayload, AtlasOverviewPayload, AtlasRegionPayload } from "./types";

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
  regionPath: string,
  basePath = "multiscale-map",
): Promise<AtlasRegionPayload> {
  return readJson<AtlasRegionPayload>(fetcher, buildArtifactUrl(`${basePath}/${regionPath}`));
}
