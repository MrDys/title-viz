declare global {
  interface Window {
    __TITLE_VIZ_ARTIFACT_BASE_URL__?: string | null;
  }
}

function trimTrailingSlash(value: string): string {
  return value.replace(/\/+$/, "");
}

function resolveDefaultArtifactBaseUrl(): string {
  if (typeof document === "undefined") {
    return "/data";
  }
  return new URL("data", document.baseURI).toString().replace(/\/$/, "");
}

function resolveConfiguredArtifactBaseUrl(): string | null {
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

export const artifactBaseUrl = trimTrailingSlash(resolveConfiguredArtifactBaseUrl() ?? resolveDefaultArtifactBaseUrl());

export function buildArtifactUrl(path: string): string {
  const normalizedPath = path.replace(/^\/+/, "");
  return `${artifactBaseUrl}/${normalizedPath}`;
}
