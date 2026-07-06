"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.artifactBaseUrl = void 0;
exports.buildArtifactUrl = buildArtifactUrl;
function trimTrailingSlash(value) {
    return value.replace(/\/+$/, "");
}
function resolveDefaultArtifactBaseUrl() {
    if (typeof document === "undefined") {
        return "/data";
    }
    return new URL("data", document.baseURI).toString().replace(/\/$/, "");
}
function resolveConfiguredArtifactBaseUrl() {
    if (typeof window === "undefined") {
        return null;
    }
    const configured = window.__TITLE_VIZ_ARTIFACT_BASE_URL__;
    if (typeof configured !== "string") {
        return null;
    }
    const trimmed = configured.trim();
    return trimmed.length > 0 ? trimmed : null;
}
exports.artifactBaseUrl = trimTrailingSlash(resolveConfiguredArtifactBaseUrl() ?? resolveDefaultArtifactBaseUrl());
function buildArtifactUrl(path) {
    const normalizedPath = path.replace(/^\/+/, "");
    return `${exports.artifactBaseUrl}/${normalizedPath}`;
}
