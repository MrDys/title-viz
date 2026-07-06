import { loadAtlasRegion } from "./artifacts";
import type { AtlasManifestPayload, AtlasRegionPayload } from "./types";

type Fetcher = (input: string) => Promise<{ ok: boolean; json: () => Promise<unknown> }>;

export function findLoadedRegionForTmdbId(
  atlasRegions: Record<string, AtlasRegionPayload>,
  tmdbId: number,
): AtlasRegionPayload | null {
  for (const region of Object.values(atlasRegions)) {
    if (region.nodes.some((node) => node.tmdb_id === tmdbId)) {
      return region;
    }
  }
  return null;
}

export async function ensureRegionForTmdbId(
  fetcher: Fetcher,
  manifest: AtlasManifestPayload,
  atlasRegions: Record<string, AtlasRegionPayload>,
  tmdbId: number,
): Promise<{ region: AtlasRegionPayload | null; loadedRegions: Record<string, AtlasRegionPayload> }> {
  const existing = findLoadedRegionForTmdbId(atlasRegions, tmdbId);
  if (existing) {
    return { region: existing, loadedRegions: atlasRegions };
  }

  const loadedRegions = { ...atlasRegions };
  for (const regionEntry of manifest.regions ?? []) {
    if (loadedRegions[regionEntry.cluster_id]) {
      continue;
    }
    const region = await loadAtlasRegion(fetcher, regionEntry.path);
    loadedRegions[region.cluster_id] = region;
    if (region.nodes.some((node) => node.tmdb_id === tmdbId)) {
      return { region, loadedRegions };
    }
  }

  return { region: null, loadedRegions };
}
