import "./app.css";

import { startTransition, useEffect, useState } from "react";

import {
  applyAtlasReady,
  applyAtlasRegionLoaded,
  applyNeighborhoodError,
  applyNeighborhoodLoaded,
  applyViewportChanged,
  createInitialAppState,
  startAtlasRegionLoad,
  startNeighborhoodLoad,
  type ViewportState,
} from "./state";
import { ensureRegionForTmdbId, loadAtlasManifest, loadAtlasOverview, loadAtlasRegion, NeighborhoodMap } from "../map";
import { loadExactNeighborhood } from "../neighborhood";
import { DetailPanel } from "../panels";

function deriveRegionCenter(region: { nodes: Array<{ x: number; y: number }> }) {
  const bounds = region.nodes.reduce(
    (accumulator, node) => ({
      minX: Math.min(accumulator.minX, node.x),
      maxX: Math.max(accumulator.maxX, node.x),
      minY: Math.min(accumulator.minY, node.y),
      maxY: Math.max(accumulator.maxY, node.y),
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
  };
}

export function App() {
  const [appState, setAppState] = useState(createInitialAppState);

  useEffect(() => {
    let cancelled = false;

    loadAtlasManifest(window.fetch.bind(window))
      .then(async (atlasManifest) => {
        const atlasOverview = await loadAtlasOverview(window.fetch.bind(window), atlasManifest);
        if (cancelled) {
          return;
        }
        setAppState((current) => applyAtlasReady(current, atlasManifest, atlasOverview));
      })
      .catch(() => {
        if (cancelled) {
          return;
        }
        setAppState((current) => applyNeighborhoodError(current, "Atlas artifacts failed to load."));
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const selectedRegion = appState.selectedClusterId ? appState.atlasRegions[appState.selectedClusterId] ?? null : null;
  const exitOverview = () => {
    setAppState((current) => ({
      ...current,
      selectedClusterId: null,
      pendingClusterId: null,
      selectedNeighborhood: null,
      pendingNeighborhoodId: null,
      status: "idle",
      message: null,
      viewport: {
        ...current.viewport,
        zoom: 1,
      },
    }));
  };

  const exitNeighborhood = () => {
    setAppState((current) => ({
      ...current,
      selectedNeighborhood: null,
      pendingNeighborhoodId: null,
      status: "idle",
      message: null,
      viewport: {
        ...current.viewport,
        zoom: Math.max(1.55, Math.min(current.viewport.zoom, 1.8)),
      },
    }));
  };

  const selectTitle = (tmdbId: number) => {
    startTransition(() => {
      setAppState((current) => startNeighborhoodLoad(current, tmdbId));

      void (async () => {
        try {
          if (appState.atlasManifest) {
            const { region, loadedRegions } = await ensureRegionForTmdbId(
              window.fetch.bind(window),
              appState.atlasManifest,
              appState.atlasRegions,
              tmdbId,
            );
            setAppState((current) => ({
              ...current,
              atlasRegions: loadedRegions,
              selectedClusterId: region?.cluster_id ?? current.selectedClusterId,
              pendingClusterId: null,
              viewport: {
                ...current.viewport,
                centerX:
                  region?.nodes.find((node) => node.tmdb_id === tmdbId)?.x ??
                  region?.nodes[0]?.x ??
                  current.viewport.centerX,
                centerY:
                  region?.nodes.find((node) => node.tmdb_id === tmdbId)?.y ??
                  region?.nodes[0]?.y ??
                  current.viewport.centerY,
                zoom: Math.max(current.viewport.zoom, 2.2),
              },
            }));
          }

          const payload = await loadExactNeighborhood(window.fetch.bind(window), tmdbId);
          setAppState((current) => applyNeighborhoodLoaded(current, payload));
        } catch {
          setAppState((current) => applyNeighborhoodError(current, "Neighborhood artifacts failed to load."));
        }
      })();
    });
  };

  const selectCluster = (clusterId: string) => {
    const existing = appState.atlasRegions[clusterId];
    const overviewCluster = appState.atlasOverview?.clusters.find((cluster) => cluster.cluster_id === clusterId) ?? null;
    if (existing) {
      const center = deriveRegionCenter(existing);
      setAppState((current) => ({
        ...current,
        selectedClusterId: clusterId,
        viewport: {
          ...current.viewport,
          centerX: center.centerX,
          centerY: center.centerY,
          zoom: Math.max(current.viewport.zoom, 1.5),
        },
      }));
      return;
    }

    const regionRef =
      overviewCluster ??
      appState.atlasManifest?.regions?.find((region) => region.cluster_id === clusterId) ??
      null;
    if (!regionRef) {
      return;
    }

    setAppState((current) => startAtlasRegionLoad(current, clusterId));
    void loadAtlasRegion(window.fetch.bind(window), regionRef)
      .then((payload) => {
        const center = deriveRegionCenter(payload);
        setAppState((current) =>
          applyViewportChanged(
            applyAtlasRegionLoaded(current, payload, clusterId),
            {
              ...current.viewport,
              centerX: center.centerX,
              centerY: center.centerY,
              zoom: Math.max(current.viewport.zoom, 1.5),
            },
          ),
        );
      })
      .catch(() => {
        setAppState((current) => applyNeighborhoodError(current, "Atlas region failed to load."));
      });
  };

  const handleViewportChange = (nextViewport: ViewportState) => {
    setAppState((current) => applyViewportChanged(current, nextViewport));
  };

  return (
    <div className="shell">
      <div className="app-frame">
        <header className="topbar">
          <div className="topbar-copy">
            <h1>Movie Title Cinematic Universe</h1>
            <p className="topbar-explainer">A browseable map of movies grouped by title similarity.</p>
          </div>
        </header>

        <main className="layout">
          <section className="canvas-card">
            <NeighborhoodMap
              overview={appState.atlasOverview}
              region={selectedRegion}
              pendingClusterId={appState.pendingClusterId}
              selectedClusterId={appState.selectedClusterId}
              neighborhood={appState.selectedNeighborhood}
              viewport={appState.viewport}
              loading={appState.status === "loading-neighborhood"}
              onClusterSelect={selectCluster}
              onTitleSelect={selectTitle}
              onOverviewExit={exitOverview}
              onNeighborhoodExit={exitNeighborhood}
              onViewportChange={handleViewportChange}
            />
          </section>

          <aside className="sidebar">
            <DetailPanel
              region={selectedRegion}
              neighborhood={appState.selectedNeighborhood}
              status={appState.status}
              message={appState.message}
              onTitleSelect={selectTitle}
            />
          </aside>
        </main>
      </div>
    </div>
  );
}
