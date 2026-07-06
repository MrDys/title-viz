import { buildArtifactUrl } from "../config";
import type { ExactNeighborhoodPayload } from "./types";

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

export function loadExactNeighborhood(
  fetcher: Fetcher,
  tmdbId: number,
  basePath = "exact-neighborhood",
): Promise<ExactNeighborhoodPayload> {
  return readJson<ExactNeighborhoodPayload>(fetcher, buildArtifactUrl(`${basePath}/${tmdbId}.json`));
}
