"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.createInitialAppState = createInitialAppState;
exports.applyAtlasReady = applyAtlasReady;
exports.applyViewportChanged = applyViewportChanged;
exports.startAtlasRegionLoad = startAtlasRegionLoad;
exports.applyAtlasRegionLoaded = applyAtlasRegionLoaded;
exports.startNeighborhoodLoad = startNeighborhoodLoad;
exports.applyNeighborhoodLoaded = applyNeighborhoodLoaded;
exports.applyNeighborhoodError = applyNeighborhoodError;
function createInitialAppState() {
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
function deriveInitialViewport(atlasOverview) {
    const bounds = atlasOverview.clusters.reduce((accumulator, cluster) => ({
        minX: Math.min(accumulator.minX, cluster.bounds.min_x),
        maxX: Math.max(accumulator.maxX, cluster.bounds.max_x),
        minY: Math.min(accumulator.minY, cluster.bounds.min_y),
        maxY: Math.max(accumulator.maxY, cluster.bounds.max_y),
    }), {
        minX: Number.POSITIVE_INFINITY,
        maxX: Number.NEGATIVE_INFINITY,
        minY: Number.POSITIVE_INFINITY,
        maxY: Number.NEGATIVE_INFINITY,
    });
    return {
        centerX: (bounds.minX + bounds.maxX) / 2,
        centerY: (bounds.minY + bounds.maxY) / 2,
        zoom: 1,
    };
}
function applyAtlasReady(state, atlasManifest, atlasOverview) {
    return {
        ...state,
        atlasManifest,
        atlasOverview,
        viewport: deriveInitialViewport(atlasOverview),
        status: "idle",
        message: null,
    };
}
function applyViewportChanged(state, viewport) {
    return {
        ...state,
        viewport,
    };
}
function startAtlasRegionLoad(state, clusterId) {
    return {
        ...state,
        status: "loading-region",
        pendingClusterId: clusterId,
        message: null,
    };
}
function applyAtlasRegionLoaded(state, payload, selectedClusterId = payload.cluster_id) {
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
function startNeighborhoodLoad(state, tmdbId) {
    return {
        ...state,
        status: "loading-neighborhood",
        pendingNeighborhoodId: tmdbId,
        message: null,
    };
}
function applyNeighborhoodLoaded(state, payload) {
    return {
        ...state,
        selectedNeighborhood: payload,
        pendingNeighborhoodId: null,
        status: payload.neighbors.length === 0 ? "empty-neighborhood" : "ready",
        message: payload.neighbors.length === 0 ? "This title has a sparse local neighborhood in the current artifact sample." : null,
    };
}
function applyNeighborhoodError(state, message) {
    return {
        ...state,
        pendingNeighborhoodId: null,
        status: "error",
        message,
    };
}
