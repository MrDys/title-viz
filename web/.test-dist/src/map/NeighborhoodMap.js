"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.NeighborhoodMap = NeighborhoodMap;
const jsx_runtime_1 = require("react/jsx-runtime");
const react_1 = require("react");
const WORLD_SCALE = 320;
const MIN_ZOOM = 0.75;
const MAX_ZOOM = 3;
const REGION_ZOOM_THRESHOLD = 1.45;
const CLUSTER_OVERSCAN = 160;
const NODE_OVERSCAN = 120;
function clampZoom(value) {
    return Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, value));
}
function useContainerSize() {
    const ref = (0, react_1.useRef)(null);
    const [size, setSize] = (0, react_1.useState)({ width: 0, height: 0 });
    (0, react_1.useEffect)(() => {
        if (!ref.current) {
            return;
        }
        const observer = new ResizeObserver((entries) => {
            const entry = entries[0];
            if (!entry) {
                return;
            }
            setSize({
                width: entry.contentRect.width,
                height: entry.contentRect.height,
            });
        });
        observer.observe(ref.current);
        return () => observer.disconnect();
    }, []);
    return { ref, size };
}
function worldToScreen(x, y, viewport, width, height) {
    const scale = WORLD_SCALE * viewport.zoom;
    return {
        left: (x - viewport.centerX) * scale + width / 2,
        top: (y - viewport.centerY) * scale + height / 2,
    };
}
function pickVisibleOverviewClusters(overview, viewport, width, height) {
    const maxClusters = viewport.zoom < 1.1 ? 28 : viewport.zoom < 1.35 ? 42 : 64;
    const minDistance = viewport.zoom < 1.1 ? 150 : viewport.zoom < 1.35 ? 120 : 96;
    const ordered = overview.clusters
        .map((cluster) => ({
        cluster,
        position: worldToScreen(cluster.centroid.x, cluster.centroid.y, viewport, width, height),
    }))
        .filter(({ position }) => position.left >= -CLUSTER_OVERSCAN &&
        position.left <= width + CLUSTER_OVERSCAN &&
        position.top >= -CLUSTER_OVERSCAN &&
        position.top <= height + CLUSTER_OVERSCAN)
        .sort((left, right) => right.cluster.node_count - left.cluster.node_count || left.cluster.label.localeCompare(right.cluster.label));
    const kept = [];
    for (const item of ordered) {
        const overlaps = kept.some((keptItem) => Math.hypot(item.position.left - keptItem.position.left, item.position.top - keptItem.position.top) < minDistance);
        if (overlaps) {
            continue;
        }
        kept.push(item);
        if (kept.length >= maxClusters) {
            break;
        }
    }
    return kept;
}
function pickVisibleRegionNodes(region, viewport, width, height) {
    return region.nodes
        .map((node) => ({
        node,
        position: worldToScreen(node.x, node.y, viewport, width, height),
    }))
        .filter(({ position }) => position.left >= -NODE_OVERSCAN &&
        position.left <= width + NODE_OVERSCAN &&
        position.top >= -NODE_OVERSCAN &&
        position.top <= height + NODE_OVERSCAN);
}
function NeighborhoodMap({ overview, region, pendingClusterId, neighborhood, viewport, loading, onClusterSelect, onTitleSelect, onViewportChange, }) {
    const { ref, size } = useContainerSize();
    const dragStateRef = (0, react_1.useRef)(null);
    const [isDragging, setIsDragging] = (0, react_1.useState)(false);
    const showRegion = Boolean(region && viewport.zoom >= REGION_ZOOM_THRESHOLD);
    const visibleOverviewClusters = (0, react_1.useMemo)(() => (overview && size.width > 0 && size.height > 0 ? pickVisibleOverviewClusters(overview, viewport, size.width, size.height) : []), [overview, viewport, size.width, size.height]);
    const visibleRegionNodes = (0, react_1.useMemo)(() => (region && size.width > 0 && size.height > 0 ? pickVisibleRegionNodes(region, viewport, size.width, size.height) : []), [region, viewport, size.width, size.height]);
    const handleZoom = (nextZoom) => {
        onViewportChange({
            ...viewport,
            zoom: clampZoom(nextZoom),
        });
    };
    const handlePointerDown = (event) => {
        if (event.target !== event.currentTarget) {
            return;
        }
        dragStateRef.current = {
            pointerId: event.pointerId,
            startX: event.clientX,
            startY: event.clientY,
            centerX: viewport.centerX,
            centerY: viewport.centerY,
        };
        event.currentTarget.setPointerCapture(event.pointerId);
        setIsDragging(true);
    };
    const handlePointerMove = (event) => {
        const dragState = dragStateRef.current;
        if (!dragState || dragState.pointerId !== event.pointerId) {
            return;
        }
        const scale = WORLD_SCALE * viewport.zoom;
        const deltaX = (event.clientX - dragState.startX) / scale;
        const deltaY = (event.clientY - dragState.startY) / scale;
        onViewportChange({
            centerX: dragState.centerX - deltaX,
            centerY: dragState.centerY - deltaY,
            zoom: viewport.zoom,
        });
    };
    const handlePointerUp = (event) => {
        const dragState = dragStateRef.current;
        if (!dragState || dragState.pointerId !== event.pointerId) {
            return;
        }
        dragStateRef.current = null;
        setIsDragging(false);
        event.currentTarget.releasePointerCapture(event.pointerId);
    };
    const handleWheel = (event) => {
        event.preventDefault();
        const nextZoom = clampZoom(viewport.zoom * (event.deltaY > 0 ? 0.92 : 1.08));
        const rect = event.currentTarget.getBoundingClientRect();
        const cursorX = event.clientX - rect.left;
        const cursorY = event.clientY - rect.top;
        const scale = WORLD_SCALE * viewport.zoom;
        const nextScale = WORLD_SCALE * nextZoom;
        const worldX = viewport.centerX + (cursorX - rect.width / 2) / scale;
        const worldY = viewport.centerY + (cursorY - rect.height / 2) / scale;
        onViewportChange({
            centerX: worldX - (cursorX - rect.width / 2) / nextScale,
            centerY: worldY - (cursorY - rect.height / 2) / nextScale,
            zoom: nextZoom,
        });
    };
    return ((0, jsx_runtime_1.jsxs)("div", { className: isDragging ? "map-frame map-frame-dragging" : "map-frame", children: [(0, jsx_runtime_1.jsx)("div", { ref: ref, className: "atlas-stage", "aria-live": "polite", onPointerDown: handlePointerDown, onPointerMove: handlePointerMove, onPointerUp: handlePointerUp, onPointerCancel: handlePointerUp, onWheel: handleWheel, children: showRegion && region
                    ? visibleRegionNodes.map(({ node, position }) => {
                        const isSelected = neighborhood?.tmdb_id === node.tmdb_id;
                        return ((0, jsx_runtime_1.jsxs)("button", { className: isSelected ? "atlas-node atlas-node-selected" : "atlas-node", style: { left: `${position.left}px`, top: `${position.top}px` }, type: "button", onClick: () => onTitleSelect(node.tmdb_id), children: [(0, jsx_runtime_1.jsx)("strong", { children: node.display_title }), node.original_title !== node.display_title ? (0, jsx_runtime_1.jsx)("small", { children: node.original_title }) : null] }, node.tmdb_id));
                    })
                    : visibleOverviewClusters.map(({ cluster, position }) => ((0, jsx_runtime_1.jsxs)("button", { className: pendingClusterId === cluster.cluster_id ? "cluster-node cluster-node-pending" : "cluster-node", style: {
                            left: `${position.left}px`,
                            top: `${position.top}px`,
                            minWidth: `${Math.max(136, Math.min(240, 120 + cluster.node_count * 0.03))}px`,
                        }, type: "button", onClick: () => onClusterSelect(cluster.cluster_id), children: [(0, jsx_runtime_1.jsx)("strong", { children: cluster.label }), (0, jsx_runtime_1.jsxs)("small", { children: [cluster.node_count, " titles"] })] }, cluster.cluster_id))) }), (0, jsx_runtime_1.jsxs)("div", { className: "map-controls", children: [(0, jsx_runtime_1.jsxs)("button", { type: "button", onClick: () => handleZoom(viewport.zoom - 0.22), children: [(0, jsx_runtime_1.jsx)("span", { className: "zoom-icon", "aria-hidden": "true", children: (0, jsx_runtime_1.jsxs)("svg", { viewBox: "0 0 16 16", fill: "none", xmlns: "http://www.w3.org/2000/svg", children: [(0, jsx_runtime_1.jsx)("circle", { cx: "6.75", cy: "6.75", r: "4.75", stroke: "currentColor", strokeWidth: "1.4" }), (0, jsx_runtime_1.jsx)("path", { d: "M10.4 10.4L14 14", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" }), (0, jsx_runtime_1.jsx)("path", { d: "M4.8 6.75H8.7", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" })] }) }), (0, jsx_runtime_1.jsx)("span", { children: "Zoom out" })] }), (0, jsx_runtime_1.jsxs)("button", { type: "button", onClick: () => handleZoom(viewport.zoom + 0.22), children: [(0, jsx_runtime_1.jsx)("span", { className: "zoom-icon", "aria-hidden": "true", children: (0, jsx_runtime_1.jsxs)("svg", { viewBox: "0 0 16 16", fill: "none", xmlns: "http://www.w3.org/2000/svg", children: [(0, jsx_runtime_1.jsx)("circle", { cx: "6.75", cy: "6.75", r: "4.75", stroke: "currentColor", strokeWidth: "1.4" }), (0, jsx_runtime_1.jsx)("path", { d: "M10.4 10.4L14 14", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" }), (0, jsx_runtime_1.jsx)("path", { d: "M6.75 4.8V8.7", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" }), (0, jsx_runtime_1.jsx)("path", { d: "M4.8 6.75H8.7", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" })] }) }), (0, jsx_runtime_1.jsx)("span", { children: "Zoom in" })] })] }), !overview ? ((0, jsx_runtime_1.jsxs)("div", { className: "canvas-placeholder", children: [(0, jsx_runtime_1.jsx)("span", { children: "Atlas home" }), (0, jsx_runtime_1.jsx)("p", { children: "Loading the coarse atlas view." })] })) : null, loading ? ((0, jsx_runtime_1.jsx)("div", { className: "map-overlay", children: (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("strong", { children: "Loading nearby titles" }), (0, jsx_runtime_1.jsx)("p", { children: "Keeping the current view in place." })] }) })) : null, !loading && pendingClusterId ? ((0, jsx_runtime_1.jsx)("div", { className: "map-overlay", children: (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("strong", { children: "Loading deeper atlas detail" }), (0, jsx_runtime_1.jsx)("p", { children: "Keeping the current view in place." })] }) })) : null] }));
}
