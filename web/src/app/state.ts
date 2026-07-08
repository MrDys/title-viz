import type { AtlasManifestPayload, AtlasOverviewPayload, AtlasRegionPayload } from "../map/types";
import type { AppStatus, ExactNeighborhoodPayload } from "../neighborhood/types";

export type ViewportState = {
  centerX: number;
  centerY: number;
  zoom: number;
};

export type AppState = {
  status: AppStatus;
  atlasManifest: AtlasManifestPayload | null;
  atlasOverview: AtlasOverviewPayload | null;
  atlasRegions: Record<string, AtlasRegionPayload>;
  selectedClusterId: string | null;
  pendingClusterId: string | null;
  selectedNeighborhood: ExactNeighborhoodPayload | null;
  pendingNeighborhoodId: number | null;
  viewport: ViewportState;
  message: string | null;
};

export function createInitialAppState(): AppState {
  return {
    status: "loading-index",
    atlasManifest: null,
    atlasOverview: null,
    atlasRegions: {},
    selectedClusterId: null,
    pendingClusterId: null,
    selectedNeighborhood: null,
    pendingNeighborhoodId: null,
    viewport: {
      centerX: 0,
      centerY: 0,
      zoom: 1,
    },
    message: null,
  };
}

function deriveInitialViewport(atlasOverview: AtlasOverviewPayload): ViewportState {
  const bounds = atlasOverview.clusters.reduce(
    (accumulator, cluster) => ({
      minX: Math.min(accumulator.minX, cluster.bounds.min_x),
      maxX: Math.max(accumulator.maxX, cluster.bounds.max_x),
      minY: Math.min(accumulator.minY, cluster.bounds.min_y),
      maxY: Math.max(accumulator.maxY, cluster.bounds.max_y),
    }),
    {
      minX: Number.POSITIVE_INFINITY,
      maxX: Number.NEGATIVE_INFINITY,
      minY: Number.POSITIVE_INFINITY,
      maxY: Number.NEGATIVE_INFINITY,
    },
  );

  return {
    centerX: (bounds.minX + bounds.maxX) / 2,
    centerY: (bounds.minY + bounds.maxY) / 2,
    zoom: 1,
  };
}

export function applyAtlasReady(
  state: AppState,
  atlasManifest: AtlasManifestPayload,
  atlasOverview: AtlasOverviewPayload,
): AppState {
  return {
    ...state,
    atlasManifest,
    atlasOverview,
    viewport: deriveInitialViewport(atlasOverview),
    status: "idle",
    message: null,
  };
}

export function applyViewportChanged(state: AppState, viewport: ViewportState): AppState {
  return {
    ...state,
    viewport,
  };
}

export function startAtlasRegionLoad(state: AppState, clusterId: string): AppState {
  return {
    ...state,
    status: "loading-region",
    pendingClusterId: clusterId,
    message: null,
  };
}

export function applyAtlasRegionLoaded(
  state: AppState,
  payload: AtlasRegionPayload,
  selectedClusterId = payload.cluster_id,
): AppState {
  const nextStatus = state.status === "loading-region" ? "idle" : state.status;
  return {
    ...state,
    atlasRegions: {
      ...state.atlasRegions,
      [payload.cluster_id]: payload,
    },
    selectedClusterId,
    pendingClusterId: null,
    selectedNeighborhood: state.selectedClusterId === selectedClusterId ? state.selectedNeighborhood : null,
    pendingNeighborhoodId: state.selectedClusterId === selectedClusterId ? state.pendingNeighborhoodId : null,
    status: nextStatus,
    message: null,
  };
}

export function startNeighborhoodLoad(state: AppState, tmdbId: number): AppState {
  return {
    ...state,
    status: "loading-neighborhood",
    pendingNeighborhoodId: tmdbId,
    message: null,
  };
}

export function applyNeighborhoodLoaded(state: AppState, payload: ExactNeighborhoodPayload): AppState {
  return {
    ...state,
    selectedNeighborhood: payload,
    pendingNeighborhoodId: null,
    status: payload.neighbors.length === 0 ? "empty-neighborhood" : "ready",
    message: payload.neighbors.length === 0 ? "This title has a sparse local neighborhood in the current artifact sample." : null,
  };
}

export function applyNeighborhoodError(state: AppState, message: string): AppState {
  return {
    ...state,
    pendingNeighborhoodId: null,
    status: "error",
    message,
  };
}
