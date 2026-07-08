"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.NeighborhoodMap = NeighborhoodMap;
const jsx_runtime_1 = require("react/jsx-runtime");
const react_1 = require("react");
const pixi_js_1 = require("pixi.js");
const WORLD_SCALE = 320;
const MIN_ZOOM = 0.7;
const MAX_ZOOM = 4.5;
const REGION_ZOOM_THRESHOLD = 1.35;
const TITLE_ZOOM_THRESHOLD = 2.05;
const PACKED_OVERVIEW_ZOOM_THRESHOLD = 0.92;
const CLUSTER_OVERSCAN = 240;
const NODE_OVERSCAN = 120;
const MAX_PACKED_CLUSTERS = 56;
const MAX_LABELED_CLUSTERS = 10;
const MAX_LABELED_NODES = 16;
const DRAG_THRESHOLD = 6;
const REGION_VIEW_PADDING = 120;
const OVERVIEW_PACK_PADDING = 18;
const LETTERBOXD_GREEN = 0x00c030;
const LETTERBOXD_ORANGE = 0xff8000;
const LETTERBOXD_BLUE = 0x40bcf4;
function clampZoom(value) {
    return Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, value));
}
function isPlaceholderLabel(label) {
    if (!label) {
        return true;
    }
    const normalized = label.trim().toLowerCase();
    return normalized === "latin" || normalized === "unknown" || normalized === "other";
}
function formatCount(value) {
    return value >= 1000 ? `${Math.round(value / 100) / 10}k` : value.toLocaleString();
}
function deriveOverviewClusterRadius(nodeCount) {
    return Math.max(16, Math.sqrt(Math.max(nodeCount, 1)) * 1.35);
}
function deriveOverviewTier(index, total) {
    if (index < Math.max(6, Math.ceil(total * 0.22))) {
        return "large";
    }
    if (index < Math.max(16, Math.ceil(total * 0.58))) {
        return "medium";
    }
    return "small";
}
function getTierPalette(tier) {
    if (tier === "large") {
        return { ring: LETTERBOXD_GREEN, fill: 0x1a251d, stroke: 0x58dc73 };
    }
    if (tier === "medium") {
        return { ring: LETTERBOXD_ORANGE, fill: 0x241d17, stroke: 0xffab58 };
    }
    return { ring: LETTERBOXD_BLUE, fill: 0x172228, stroke: 0x7cd2fb };
}
function getTierRadiusMultiplier(tier) {
    if (tier === "large") {
        return 1.12;
    }
    if (tier === "medium") {
        return 0.96;
    }
    return 0.8;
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
function getRegionBounds(region) {
    return region.nodes.reduce((accumulator, node) => ({
        minX: Math.min(accumulator.minX, node.x),
        maxX: Math.max(accumulator.maxX, node.x),
        minY: Math.min(accumulator.minY, node.y),
        maxY: Math.max(accumulator.maxY, node.y),
    }), {
        minX: Number.POSITIVE_INFINITY,
        maxX: Number.NEGATIVE_INFINITY,
        minY: Number.POSITIVE_INFINITY,
        maxY: Number.NEGATIVE_INFINITY,
    });
}
function regionToScreen(x, y, viewport, region, width, height) {
    const bounds = getRegionBounds(region);
    const spanX = Math.max(bounds.maxX - bounds.minX, 1);
    const spanY = Math.max(bounds.maxY - bounds.minY, 1);
    const fitScale = Math.min((width - REGION_VIEW_PADDING * 2) / spanX, (height - REGION_VIEW_PADDING * 2) / spanY);
    const zoomFactor = Math.max(1, viewport.zoom / REGION_ZOOM_THRESHOLD);
    const scale = fitScale * zoomFactor;
    return {
        left: (x - viewport.centerX) * scale + width / 2,
        top: (y - viewport.centerY) * scale + height / 2,
    };
}
function pickVisibleOverviewClusters(overview, width, height, selectedClusterId, pendingClusterId, hoveredClusterId) {
    const ordered = [...overview.clusters]
        .sort((left, right) => right.node_count - left.node_count ||
        left.label.localeCompare(right.label))
        .slice(0, MAX_PACKED_CLUSTERS);
    const visible = ordered.map((cluster, index) => {
        const tier = deriveOverviewTier(index, ordered.length);
        return {
            cluster,
            position: { left: 0, top: 0 },
            radius: deriveOverviewClusterRadius(cluster.node_count) * getTierRadiusMultiplier(tier),
        };
    });
    const packedVisible = packOverviewClusters(visible, width, height);
    const tierById = new Map(packedVisible.map((item, index) => [item.cluster.cluster_id, deriveOverviewTier(index, packedVisible.length)]));
    const prominent = [];
    for (const item of packedVisible) {
        const priority = item.cluster.cluster_id === selectedClusterId || item.cluster.cluster_id === pendingClusterId || prominent.length < 8;
        const farEnough = prominent.every((placed) => Math.hypot(item.position.left - placed.position.left, item.position.top - placed.position.top) >
            Math.max(placed.radius, item.radius) + 110);
        const isProminent = (priority || farEnough) && prominent.length < MAX_LABELED_CLUSTERS;
        const canLabel = (isProminent || item.cluster.cluster_id === hoveredClusterId) && !isPlaceholderLabel(item.cluster.label);
        const entry = {
            ...item,
            prominent: isProminent || item.cluster.cluster_id === selectedClusterId || item.cluster.cluster_id === pendingClusterId,
            label: canLabel ? item.cluster.label : null,
            tier: tierById.get(item.cluster.cluster_id) ?? "small",
        };
        if (entry.prominent) {
            prominent.push(entry);
        }
    }
    const labelById = new Map(prominent.map((entry) => [entry.cluster.cluster_id, entry]));
    return packedVisible.map((item) => ({
        ...(labelById.get(item.cluster.cluster_id) ?? { ...item, prominent: false, label: null }),
        tier: tierById.get(item.cluster.cluster_id) ?? "small",
    }));
}
function packOverviewClusters(clusters, width, height) {
    const gap = 8;
    const sorted = [...clusters].sort((left, right) => right.radius - left.radius || right.cluster.label.localeCompare(left.cluster.label));
    const packed = [];
    const overlaps = (candidate) => packed.some((placed) => {
        const distance = Math.hypot(candidate.x - placed.x, candidate.y - placed.y);
        return distance < candidate.radius + placed.radius + gap;
    });
    const placeWithFallback = (cluster) => {
        const step = Math.max(cluster.radius * 0.55, 12);
        const maxRadius = Math.max(width, height) * 2;
        for (let ring = 0; ring <= maxRadius; ring += step) {
            const circumference = Math.max(1, Math.ceil((Math.PI * 2 * Math.max(ring, step)) / step));
            for (let index = 0; index < circumference; index += 1) {
                const angle = (index / circumference) * Math.PI * 2;
                const candidate = {
                    cluster: cluster.cluster,
                    radius: cluster.radius,
                    x: Math.cos(angle) * ring,
                    y: Math.sin(angle) * ring,
                };
                if (!overlaps(candidate)) {
                    return candidate;
                }
            }
        }
        return {
            cluster: cluster.cluster,
            radius: cluster.radius,
            x: 0,
            y: 0,
        };
    };
    const tangentCandidates = (left, right, radius) => {
        const expandedLeft = left.radius + radius + gap;
        const expandedRight = right.radius + radius + gap;
        const dx = right.x - left.x;
        const dy = right.y - left.y;
        const distance = Math.hypot(dx, dy);
        if (distance === 0 || distance > expandedLeft + expandedRight || distance < Math.abs(expandedLeft - expandedRight)) {
            return [];
        }
        const base = (expandedLeft * expandedLeft - expandedRight * expandedRight + distance * distance) / (2 * distance);
        const heightSquared = expandedLeft * expandedLeft - base * base;
        if (heightSquared < 0) {
            return [];
        }
        const heightOffset = Math.sqrt(heightSquared);
        const unitX = dx / distance;
        const unitY = dy / distance;
        const midX = left.x + unitX * base;
        const midY = left.y + unitY * base;
        const perpX = -unitY * heightOffset;
        const perpY = unitX * heightOffset;
        return [
            { x: midX + perpX, y: midY + perpY },
            { x: midX - perpX, y: midY - perpY },
        ];
    };
    for (const cluster of sorted) {
        if (packed.length === 0) {
            packed.push({
                cluster: cluster.cluster,
                radius: cluster.radius,
                x: 0,
                y: 0,
            });
            continue;
        }
        if (packed.length === 1) {
            packed.push({
                cluster: cluster.cluster,
                radius: cluster.radius,
                x: packed[0].radius + cluster.radius + gap,
                y: 0,
            });
            continue;
        }
        let bestCandidate = null;
        let bestScore = Number.POSITIVE_INFINITY;
        for (let leftIndex = 0; leftIndex < packed.length - 1; leftIndex += 1) {
            for (let rightIndex = leftIndex + 1; rightIndex < packed.length; rightIndex += 1) {
                const left = packed[leftIndex];
                const right = packed[rightIndex];
                for (const candidatePosition of tangentCandidates(left, right, cluster.radius)) {
                    const candidate = {
                        cluster: cluster.cluster,
                        radius: cluster.radius,
                        x: candidatePosition.x,
                        y: candidatePosition.y,
                    };
                    if (overlaps(candidate)) {
                        continue;
                    }
                    const radialScore = Math.hypot(candidate.x, candidate.y);
                    const balanceScore = Math.abs(candidate.x) * 0.02 + Math.abs(candidate.y) * 0.22;
                    const score = radialScore + balanceScore;
                    if (score < bestScore) {
                        bestCandidate = candidate;
                        bestScore = score;
                    }
                }
            }
        }
        packed.push(bestCandidate ?? placeWithFallback(cluster));
    }
    const bounds = packed.reduce((accumulator, circle) => ({
        minX: Math.min(accumulator.minX, circle.x - circle.radius),
        maxX: Math.max(accumulator.maxX, circle.x + circle.radius),
        minY: Math.min(accumulator.minY, circle.y - circle.radius),
        maxY: Math.max(accumulator.maxY, circle.y + circle.radius),
    }), {
        minX: Number.POSITIVE_INFINITY,
        maxX: Number.NEGATIVE_INFINITY,
        minY: Number.POSITIVE_INFINITY,
        maxY: Number.NEGATIVE_INFINITY,
    });
    const availableWidth = Math.max(1, width - OVERVIEW_PACK_PADDING * 2);
    const availableHeight = Math.max(1, height - OVERVIEW_PACK_PADDING * 2);
    const spanX = Math.max(1, bounds.maxX - bounds.minX);
    const spanY = Math.max(1, bounds.maxY - bounds.minY);
    const scale = Math.min(availableWidth / spanX, availableHeight / spanY) * 0.985;
    const offsetX = OVERVIEW_PACK_PADDING + (availableWidth - spanX * scale) / 2;
    const offsetY = OVERVIEW_PACK_PADDING + (availableHeight - spanY * scale) / 2;
    return packed.map((circle) => ({
        cluster: circle.cluster,
        radius: circle.radius * scale,
        position: {
            left: offsetX + (circle.x - bounds.minX) * scale,
            top: offsetY + (circle.y - bounds.minY) * scale,
        },
    }));
}
function pickVisibleRegionNodes(region, viewport, width, height, neighborhood) {
    const selectedId = neighborhood?.tmdb_id ?? null;
    const neighborIds = new Set(neighborhood?.neighbors.map((neighbor) => neighbor.tmdb_id) ?? []);
    const visible = region.nodes
        .map((node) => ({
        node,
        position: regionToScreen(node.x, node.y, viewport, region, width, height),
        isSelected: node.tmdb_id === selectedId,
        isNeighbor: neighborIds.has(node.tmdb_id),
    }))
        .filter(({ position }) => position.left >= -NODE_OVERSCAN &&
        position.left <= width + NODE_OVERSCAN &&
        position.top >= -NODE_OVERSCAN &&
        position.top <= height + NODE_OVERSCAN);
    const labelCandidates = [...visible]
        .sort((left, right) => {
        const leftScore = (left.isSelected ? 10_000 : 0) +
            (left.isNeighbor ? 1_000 : 0) +
            (left.node.popularity ?? 0) * 100 +
            left.node.neighbor_count;
        const rightScore = (right.isSelected ? 10_000 : 0) +
            (right.isNeighbor ? 1_000 : 0) +
            (right.node.popularity ?? 0) * 100 +
            right.node.neighbor_count;
        return rightScore - leftScore;
    })
        .slice(0, MAX_LABELED_NODES);
    const labeledIds = new Set();
    for (const item of labelCandidates) {
        if (item.isSelected || item.isNeighbor || viewport.zoom >= 2.45 || labeledIds.size < 6) {
            labeledIds.add(item.node.tmdb_id);
        }
    }
    return visible.map((item) => ({
        ...item,
        showLabel: item.isSelected || item.isNeighbor || labeledIds.has(item.node.tmdb_id),
    }));
}
function getModeLabel(region, neighborhood) {
    if (neighborhood) {
        return "Neighborhood";
    }
    if (region) {
        return "Field";
    }
    return "Overview";
}
function buildNeighborhoodLayout(neighborhood, width, height) {
    const center = {
        left: width * 0.5,
        top: height * 0.52,
    };
    const nodes = [
        {
            tmdbId: neighborhood.tmdb_id,
            displayTitle: neighborhood.display_title,
            originalTitle: neighborhood.original_title,
            position: center,
            isSelected: true,
            similarity: 1,
        },
    ];
    const baseRadius = Math.min(width, height) * 0.16;
    for (const [index, neighbor] of neighborhood.neighbors.entries()) {
        const ring = Math.floor(index / 6);
        const slot = index % 6;
        const slotCount = ring === 0 ? Math.min(neighborhood.neighbors.length, 6) : Math.min(6, neighborhood.neighbors.length - ring * 6);
        const angle = (Math.PI * 2 * slot) / Math.max(slotCount, 1) - Math.PI / 2 + ring * 0.28;
        const similarity = Math.max(0, Math.min(1, neighbor.exact_similarity));
        const radius = baseRadius * (1 + ring * 0.58) * (1.05 - similarity * 0.4);
        nodes.push({
            tmdbId: neighbor.tmdb_id,
            displayTitle: neighbor.display_title,
            originalTitle: neighbor.original_title,
            position: {
                left: center.left + Math.cos(angle) * radius,
                top: center.top + Math.sin(angle) * radius,
            },
            isSelected: false,
            similarity,
        });
    }
    return nodes;
}
function drawRoundedRect(graphics, width, height, radius, fill, alpha, stroke) {
    graphics.roundRect(0, 0, width, height, radius).fill({ color: fill, alpha });
    if (stroke) {
        graphics.roundRect(0, 0, width, height, radius).stroke({
            color: stroke.color,
            alpha: stroke.alpha,
            width: stroke.width,
        });
    }
}
function createNodeTooltip(titleText, subtitleText, { accentColor, anchorX, anchorY }) {
    const tooltip = new pixi_js_1.Container();
    tooltip.visible = false;
    const title = new pixi_js_1.Text({
        text: titleText,
        style: {
            fill: 0xf3f6f3,
            fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
            fontSize: 14,
            fontWeight: "600",
        },
    });
    const subtitle = subtitleText
        ? new pixi_js_1.Text({
            text: subtitleText,
            style: {
                fill: 0x96a59a,
                fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
                fontSize: 12,
            },
        })
        : null;
    const boxWidth = Math.max(title.width, subtitle?.width ?? 0) + 22;
    const boxHeight = title.height + (subtitle ? subtitle.height + 2 : 0) + 16;
    const tooltipBox = new pixi_js_1.Graphics();
    drawRoundedRect(tooltipBox, boxWidth, boxHeight, 14, 0x0f1511, 0.96, {
        color: accentColor,
        alpha: 0.16,
        width: 1,
    });
    tooltipBox.x = anchorX;
    tooltipBox.y = anchorY - boxHeight / 2;
    title.x = anchorX + 11;
    title.y = tooltipBox.y + 8;
    tooltip.addChild(tooltipBox, title);
    if (subtitle) {
        subtitle.x = anchorX + 11;
        subtitle.y = title.y + title.height + 2;
        tooltip.addChild(subtitle);
    }
    return tooltip;
}
function createConstellationMark(entry, onSelect, selectedClusterId, pendingClusterId, hoveredClusterId, onHoverChange) {
    const mark = new pixi_js_1.Container();
    mark.x = entry.position.left;
    mark.y = entry.position.top;
    mark.eventMode = "static";
    mark.cursor = "pointer";
    const isActive = entry.cluster.cluster_id === selectedClusterId;
    const isPending = entry.cluster.cluster_id === pendingClusterId;
    const isHovered = entry.cluster.cluster_id === hoveredClusterId;
    const hasSelection = Boolean(selectedClusterId || pendingClusterId);
    const isDimmed = hasSelection && !isActive && !isPending;
    const palette = getTierPalette(entry.tier);
    const ring = new pixi_js_1.Graphics();
    ring.circle(0, 0, entry.radius + 14).fill({
        color: palette.ring,
        alpha: (isActive || isPending ? 0.24 : isHovered ? 0.18 : entry.prominent ? 0.13 : 0.08) * (isDimmed ? 0.32 : 1),
    });
    ring.circle(0, 0, entry.radius + 6).fill({
        color: palette.ring,
        alpha: (isActive || isPending ? 0.22 : 0.07) * (isDimmed ? 0.3 : 1),
    });
    mark.addChild(ring);
    const core = new pixi_js_1.Graphics();
    core.circle(0, 0, entry.radius).fill({
        color: isActive || isPending ? 0x223428 : palette.fill,
        alpha: isDimmed ? 0.92 : 0.98,
    });
    core.circle(0, 0, entry.radius).stroke({
        color: isActive || isPending ? LETTERBOXD_GREEN : palette.stroke,
        alpha: (isActive || isPending ? 0.48 : 0.16) * (isDimmed ? 0.38 : 1),
        width: isActive || isPending ? 2.4 : 1.3,
    });
    mark.addChild(core);
    if (entry.label) {
        const title = new pixi_js_1.Text({
            text: entry.label,
            style: {
                fill: 0xf3f6f3,
                fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
                fontSize: Math.max(15, Math.min(24, entry.radius * 0.24)),
                fontWeight: "700",
                align: "center",
            },
        });
        const meta = new pixi_js_1.Text({
            text: `${formatCount(entry.cluster.node_count)} titles`,
            style: {
                fill: 0xb2beb5,
                fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
                fontSize: Math.max(11, Math.min(15, entry.radius * 0.13)),
                align: "center",
            },
        });
        title.anchor.set(0.5, 1);
        meta.anchor.set(0.5, 0);
        title.x = 0;
        title.y = -4;
        meta.x = 0;
        meta.y = 4;
        mark.addChild(title, meta);
    }
    else if (isHovered) {
        const title = new pixi_js_1.Text({
            text: entry.cluster.label,
            style: {
                fill: 0xf3f6f3,
                fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
                fontSize: 14,
                fontWeight: "600",
            },
        });
        const meta = new pixi_js_1.Text({
            text: `${formatCount(entry.cluster.node_count)} titles`,
            style: {
                fill: 0x96a59a,
                fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
                fontSize: 11,
            },
        });
        title.anchor.set(0.5, 1);
        meta.anchor.set(0.5, 0);
        const boxWidth = Math.max(title.width, meta.width) + 22;
        const boxHeight = title.height + meta.height + 16;
        const tooltip = new pixi_js_1.Graphics();
        drawRoundedRect(tooltip, boxWidth, boxHeight, 14, 0x0f1511, 0.94, {
            color: palette.stroke,
            alpha: 0.14,
            width: 1,
        });
        tooltip.x = -boxWidth / 2;
        tooltip.y = -entry.radius - boxHeight - 12;
        title.x = 0;
        title.y = tooltip.y + boxHeight / 2 - 2;
        meta.x = 0;
        meta.y = title.y + 6;
        mark.addChild(tooltip, title, meta);
    }
    mark.on("pointerover", () => onHoverChange(entry.cluster.cluster_id));
    mark.on("pointerout", () => onHoverChange(null));
    mark.on("pointertap", () => onSelect(entry.cluster.cluster_id));
    return mark;
}
function createRegionNodeMark(entry, onSelect) {
    const mark = new pixi_js_1.Container();
    mark.x = entry.position.left;
    mark.y = entry.position.top;
    mark.eventMode = "static";
    mark.cursor = "pointer";
    mark.zIndex = entry.isSelected ? 3 : entry.isNeighbor ? 2 : 1;
    const dot = new pixi_js_1.Graphics();
    const radius = entry.isSelected ? 7 : 5.5;
    const fill = entry.isSelected ? 0x00c030 : entry.isNeighbor ? 0x7ada94 : 0xe9f1eb;
    const alpha = entry.isSelected ? 1 : entry.isNeighbor ? 0.94 : 0.72;
    if (entry.isSelected) {
        dot.circle(0, 0, radius + 10).fill({ color: 0x00c030, alpha: 0.1 });
    }
    dot.circle(0, 0, radius).fill({ color: fill, alpha });
    mark.addChild(dot);
    const subtitleText = entry.node.original_title !== entry.node.display_title ? entry.node.original_title : "";
    const hoverTooltip = createNodeTooltip(entry.node.display_title, subtitleText, {
        accentColor: entry.isSelected ? LETTERBOXD_GREEN : entry.isNeighbor ? 0x7ada94 : 0xffffff,
        anchorX: 16,
        anchorY: -18,
    });
    mark.addChild(hoverTooltip);
    if (entry.showLabel) {
        const title = new pixi_js_1.Text({
            text: entry.node.display_title,
            style: {
                fill: 0xf3f6f3,
                fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
                fontSize: entry.isSelected ? 15 : 14,
                fontWeight: entry.isSelected ? "600" : "500",
            },
        });
        title.anchor.set(0, 0);
        const subtitle = subtitleText
            ? new pixi_js_1.Text({
                text: subtitleText,
                style: {
                    fill: 0x96a59a,
                    fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
                    fontSize: 12,
                },
            })
            : null;
        const boxWidth = Math.max(title.width, subtitle?.width ?? 0) + 20;
        const boxHeight = title.height + (subtitle ? subtitle.height + 2 : 0) + 14;
        const labelBox = new pixi_js_1.Graphics();
        drawRoundedRect(labelBox, boxWidth, boxHeight, 13, 0x0f1411, 0.95, {
            color: entry.isSelected ? 0x00c030 : 0xffffff,
            alpha: entry.isSelected ? 0.24 : 0.06,
            width: 1,
        });
        labelBox.x = 14;
        labelBox.y = -boxHeight / 2;
        title.x = 24;
        title.y = -boxHeight / 2 + 7;
        mark.addChild(labelBox, title);
        if (subtitle) {
            subtitle.x = 24;
            subtitle.y = title.y + title.height + 2;
            mark.addChild(subtitle);
        }
    }
    mark.on("pointerover", () => {
        hoverTooltip.visible = !entry.showLabel;
        mark.parent?.addChild(mark);
    });
    mark.on("pointerout", () => {
        hoverTooltip.visible = false;
    });
    mark.on("pointertap", () => onSelect(entry.node.tmdb_id));
    return mark;
}
function createNeighborhoodNodeMark(entry, onSelect) {
    const mark = new pixi_js_1.Container();
    mark.x = entry.position.left;
    mark.y = entry.position.top;
    mark.eventMode = "static";
    mark.cursor = "pointer";
    mark.zIndex = entry.isSelected ? 3 : 1;
    const dot = new pixi_js_1.Graphics();
    const radius = entry.isSelected ? 9 : 6 + entry.similarity * 2;
    const fill = entry.isSelected ? 0x00c030 : 0xe9f1eb;
    const alpha = entry.isSelected ? 1 : 0.78 + entry.similarity * 0.18;
    if (entry.isSelected) {
        dot.circle(0, 0, radius + 12).fill({ color: 0x00c030, alpha: 0.12 });
    }
    dot.circle(0, 0, radius).fill({ color: fill, alpha });
    mark.addChild(dot);
    const subtitleText = entry.originalTitle !== entry.displayTitle ? entry.originalTitle : "";
    const title = new pixi_js_1.Text({
        text: entry.displayTitle,
        style: {
            fill: 0xf3f6f3,
            fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
            fontSize: entry.isSelected ? 18 : 14,
            fontWeight: entry.isSelected ? "700" : "500",
        },
    });
    title.anchor.set(0, 0);
    const subtitle = subtitleText
        ? new pixi_js_1.Text({
            text: subtitleText,
            style: {
                fill: 0x96a59a,
                fontFamily: "Suisse Intl, Avenir Next, Helvetica Neue, sans-serif",
                fontSize: 12,
            },
        })
        : null;
    const boxWidth = Math.max(title.width, subtitle?.width ?? 0) + 22;
    const boxHeight = title.height + (subtitle ? subtitle.height + 2 : 0) + 16;
    const labelBox = new pixi_js_1.Graphics();
    drawRoundedRect(labelBox, boxWidth, boxHeight, 14, 0x0f1411, entry.isSelected ? 0.98 : 0.92, {
        color: entry.isSelected ? 0x00c030 : 0xffffff,
        alpha: entry.isSelected ? 0.24 : 0.06,
        width: 1,
    });
    labelBox.x = 16;
    labelBox.y = -boxHeight / 2;
    title.x = 28;
    title.y = -boxHeight / 2 + 8;
    mark.addChild(labelBox, title);
    if (subtitle) {
        subtitle.x = 28;
        subtitle.y = title.y + title.height + 2;
        mark.addChild(subtitle);
    }
    mark.on("pointertap", () => onSelect(entry.tmdbId));
    return mark;
}
function createBackground(width, height) {
    const graphics = new pixi_js_1.Graphics();
    graphics.rect(0, 0, width, height).fill({ color: 0x0e130f, alpha: 1 });
    const stars = [
        { x: width * 0.18, y: height * 0.28, alpha: 0.08 },
        { x: width * 0.71, y: height * 0.34, alpha: 0.06 },
        { x: width * 0.63, y: height * 0.66, alpha: 0.05 },
        { x: width * 0.31, y: height * 0.72, alpha: 0.04 },
        { x: width * 0.48, y: height * 0.46, alpha: 0.05 },
    ];
    for (const star of stars) {
        graphics.circle(star.x, star.y, 1.2).fill({ color: 0xffffff, alpha: star.alpha });
    }
    return graphics;
}
function constellationSignature(entry, selectedClusterId, pendingClusterId, hoveredClusterId) {
    return [
        entry.cluster.cluster_id,
        entry.position.left.toFixed(2),
        entry.position.top.toFixed(2),
        entry.radius.toFixed(2),
        entry.label ?? "_",
        entry.prominent ? "1" : "0",
        entry.cluster.cluster_id === selectedClusterId ? "1" : "0",
        entry.cluster.cluster_id === pendingClusterId ? "1" : "0",
        entry.cluster.cluster_id === hoveredClusterId ? "1" : "0",
    ].join("|");
}
function regionNodeSignature(entry) {
    return [
        entry.node.tmdb_id,
        entry.position.left.toFixed(2),
        entry.position.top.toFixed(2),
        entry.showLabel ? "1" : "0",
        entry.isSelected ? "1" : "0",
        entry.isNeighbor ? "1" : "0",
    ].join("|");
}
function neighborhoodNodeSignature(entry) {
    return [
        entry.tmdbId,
        entry.position.left.toFixed(2),
        entry.position.top.toFixed(2),
        entry.isSelected ? "1" : "0",
        entry.similarity.toFixed(3),
    ].join("|");
}
function NeighborhoodMap({ overview, region, pendingClusterId, selectedClusterId, neighborhood, viewport, loading, onClusterSelect, onTitleSelect, onOverviewExit, onNeighborhoodExit, onViewportChange, }) {
    const { ref, size } = useContainerSize();
    const pixiHostRef = (0, react_1.useRef)(null);
    const appRef = (0, react_1.useRef)(null);
    const backgroundLayerRef = (0, react_1.useRef)(null);
    const sceneLayerRef = (0, react_1.useRef)(null);
    const overviewMarkCacheRef = (0, react_1.useRef)(new Map());
    const regionMarkCacheRef = (0, react_1.useRef)(new Map());
    const neighborhoodMarkCacheRef = (0, react_1.useRef)(new Map());
    const dragStateRef = (0, react_1.useRef)(null);
    const [isDragging, setIsDragging] = (0, react_1.useState)(false);
    const [hoveredClusterId, setHoveredClusterId] = (0, react_1.useState)(null);
    const showNeighborhood = Boolean(neighborhood);
    const showRegion = Boolean(region && !showNeighborhood);
    const visibleOverviewClusters = (0, react_1.useMemo)(() => overview && size.width > 0 && size.height > 0
        ? pickVisibleOverviewClusters(overview, size.width, size.height, selectedClusterId, pendingClusterId, hoveredClusterId)
        : [], [hoveredClusterId, overview, pendingClusterId, selectedClusterId, size.height, size.width]);
    const visibleRegionNodes = (0, react_1.useMemo)(() => region && size.width > 0 && size.height > 0
        ? pickVisibleRegionNodes(region, viewport, size.width, size.height, neighborhood)
        : [], [region, viewport, size.height, size.width, neighborhood]);
    const visibleNeighborhoodNodes = (0, react_1.useMemo)(() => neighborhood && size.width > 0 && size.height > 0
        ? buildNeighborhoodLayout(neighborhood, size.width, size.height)
        : [], [neighborhood, size.height, size.width]);
    (0, react_1.useEffect)(() => {
        let disposed = false;
        async function setup() {
            if (!pixiHostRef.current || appRef.current) {
                return;
            }
            const app = new pixi_js_1.Application();
            await app.init({
                width: Math.max(size.width, 1),
                height: Math.max(size.height, 1),
                antialias: true,
                autoDensity: true,
                backgroundAlpha: 0,
                resolution: Math.min(window.devicePixelRatio || 1, 2),
                preference: "webgl",
            });
            if (disposed) {
                app.destroy(true, true);
                return;
            }
            pixiHostRef.current.appendChild(app.canvas);
            app.canvas.className = "atlas-pixi-canvas";
            const backgroundLayer = new pixi_js_1.Graphics();
            const sceneLayer = new pixi_js_1.Container();
            sceneLayer.sortableChildren = true;
            app.stage.addChild(backgroundLayer);
            app.stage.addChild(sceneLayer);
            appRef.current = app;
            backgroundLayerRef.current = backgroundLayer;
            sceneLayerRef.current = sceneLayer;
        }
        void setup();
        return () => {
            disposed = true;
            const app = appRef.current;
            if (app) {
                app.destroy(true, true);
            }
            appRef.current = null;
            backgroundLayerRef.current = null;
            sceneLayerRef.current = null;
            overviewMarkCacheRef.current.clear();
            regionMarkCacheRef.current.clear();
            neighborhoodMarkCacheRef.current.clear();
        };
    }, [size.height, size.width]);
    (0, react_1.useEffect)(() => {
        const app = appRef.current;
        if (!app || size.width <= 0 || size.height <= 0) {
            return;
        }
        app.renderer.resize(size.width, size.height);
        const oldBackground = backgroundLayerRef.current;
        if (oldBackground) {
            app.stage.removeChild(oldBackground);
            oldBackground.destroy();
        }
        const background = createBackground(size.width, size.height);
        backgroundLayerRef.current = background;
        app.stage.addChildAt(background, 0);
    }, [size.height, size.width]);
    (0, react_1.useEffect)(() => {
        const sceneLayer = sceneLayerRef.current;
        if (!sceneLayer) {
            return;
        }
        const nextChildren = [];
        if (showNeighborhood && neighborhood) {
            const nextKeys = new Set();
            for (const node of visibleNeighborhoodNodes) {
                nextKeys.add(node.tmdbId);
                const signature = neighborhoodNodeSignature(node);
                const cached = neighborhoodMarkCacheRef.current.get(node.tmdbId);
                if (!cached || cached.signature !== signature) {
                    cached?.container.destroy({ children: true });
                    neighborhoodMarkCacheRef.current.set(node.tmdbId, {
                        container: createNeighborhoodNodeMark(node, onTitleSelect),
                        signature,
                    });
                }
                nextChildren.push(neighborhoodMarkCacheRef.current.get(node.tmdbId).container);
            }
            for (const [key, value] of neighborhoodMarkCacheRef.current) {
                if (!nextKeys.has(key)) {
                    value.container.destroy({ children: true });
                    neighborhoodMarkCacheRef.current.delete(key);
                }
            }
        }
        else if (showRegion) {
            const nextKeys = new Set();
            for (const node of visibleRegionNodes) {
                nextKeys.add(node.node.tmdb_id);
                const signature = regionNodeSignature(node);
                const cached = regionMarkCacheRef.current.get(node.node.tmdb_id);
                if (!cached || cached.signature !== signature) {
                    cached?.container.destroy({ children: true });
                    regionMarkCacheRef.current.set(node.node.tmdb_id, {
                        container: createRegionNodeMark(node, onTitleSelect),
                        signature,
                    });
                }
                nextChildren.push(regionMarkCacheRef.current.get(node.node.tmdb_id).container);
            }
            for (const [key, value] of regionMarkCacheRef.current) {
                if (!nextKeys.has(key)) {
                    value.container.destroy({ children: true });
                    regionMarkCacheRef.current.delete(key);
                }
            }
        }
        else {
            const nextKeys = new Set();
            const orderedOverviewClusters = [...visibleOverviewClusters].sort((left, right) => {
                const leftPriority = left.cluster.cluster_id === hoveredClusterId ? 1 : 0;
                const rightPriority = right.cluster.cluster_id === hoveredClusterId ? 1 : 0;
                return leftPriority - rightPriority;
            });
            for (const cluster of orderedOverviewClusters) {
                nextKeys.add(cluster.cluster.cluster_id);
                const signature = constellationSignature(cluster, selectedClusterId, pendingClusterId, hoveredClusterId);
                const cached = overviewMarkCacheRef.current.get(cluster.cluster.cluster_id);
                if (!cached || cached.signature !== signature) {
                    cached?.container.destroy({ children: true });
                    overviewMarkCacheRef.current.set(cluster.cluster.cluster_id, {
                        container: createConstellationMark(cluster, onClusterSelect, selectedClusterId, pendingClusterId, hoveredClusterId, setHoveredClusterId),
                        signature,
                    });
                }
                nextChildren.push(overviewMarkCacheRef.current.get(cluster.cluster.cluster_id).container);
            }
            for (const [key, value] of overviewMarkCacheRef.current) {
                if (!nextKeys.has(key)) {
                    value.container.destroy({ children: true });
                    overviewMarkCacheRef.current.delete(key);
                }
            }
        }
        sceneLayer.removeChildren();
        for (const child of nextChildren) {
            sceneLayer.addChild(child);
        }
    }, [
        onClusterSelect,
        onTitleSelect,
        showNeighborhood,
        pendingClusterId,
        hoveredClusterId,
        neighborhood,
        selectedClusterId,
        showRegion,
        visibleNeighborhoodNodes,
        visibleOverviewClusters,
        visibleRegionNodes,
    ]);
    const handleZoom = (nextZoom) => {
        const clampedZoom = clampZoom(nextZoom);
        if (showNeighborhood && clampedZoom < TITLE_ZOOM_THRESHOLD) {
            onNeighborhoodExit();
            onViewportChange({
                ...viewport,
                zoom: Math.max(REGION_ZOOM_THRESHOLD + 0.05, clampedZoom),
            });
            return;
        }
        if (showRegion && clampedZoom < REGION_ZOOM_THRESHOLD) {
            onOverviewExit();
            return;
        }
        if (!showRegion && !showNeighborhood) {
            return;
        }
        onViewportChange({
            ...viewport,
            zoom: clampedZoom,
        });
    };
    const handlePointerDown = (event) => {
        if (!showRegion && !showNeighborhood) {
            return;
        }
        dragStateRef.current = {
            pointerId: event.pointerId,
            startX: event.clientX,
            startY: event.clientY,
            centerX: viewport.centerX,
            centerY: viewport.centerY,
            dragging: false,
        };
    };
    const handlePointerMove = (event) => {
        if (!showRegion && !showNeighborhood) {
            return;
        }
        const dragState = dragStateRef.current;
        if (!dragState || dragState.pointerId !== event.pointerId) {
            return;
        }
        const distance = Math.hypot(event.clientX - dragState.startX, event.clientY - dragState.startY);
        if (!dragState.dragging) {
            if (distance < DRAG_THRESHOLD) {
                return;
            }
            dragState.dragging = true;
            event.currentTarget.setPointerCapture(event.pointerId);
            setIsDragging(true);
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
        if (dragState.dragging) {
            setIsDragging(false);
            event.currentTarget.releasePointerCapture(event.pointerId);
        }
    };
    const handleWheel = (event) => {
        event.preventDefault();
        if (!showRegion && !showNeighborhood) {
            return;
        }
        const nextZoom = clampZoom(viewport.zoom * (event.deltaY > 0 ? 0.92 : 1.08));
        if (showNeighborhood && nextZoom < TITLE_ZOOM_THRESHOLD) {
            onNeighborhoodExit();
            onViewportChange({
                ...viewport,
                zoom: Math.max(REGION_ZOOM_THRESHOLD + 0.05, nextZoom),
            });
            return;
        }
        if (showRegion && nextZoom < REGION_ZOOM_THRESHOLD) {
            onOverviewExit();
            return;
        }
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
    return ((0, jsx_runtime_1.jsxs)("div", { className: isDragging ? "map-frame map-frame-dragging" : "map-frame", children: [(0, jsx_runtime_1.jsxs)("div", { ref: ref, className: "atlas-stage", "aria-live": "polite", onPointerDown: handlePointerDown, onPointerMove: handlePointerMove, onPointerUp: handlePointerUp, onPointerCancel: handlePointerUp, onWheel: handleWheel, children: [(0, jsx_runtime_1.jsx)("div", { ref: pixiHostRef, className: "atlas-pixi-host" }), (0, jsx_runtime_1.jsxs)("div", { className: "map-hud", children: [(0, jsx_runtime_1.jsx)("span", { className: "map-hud-label", children: getModeLabel(region, neighborhood) }), (0, jsx_runtime_1.jsx)("strong", { children: showNeighborhood && neighborhood
                                    ? neighborhood.display_title
                                    : showRegion && region && !isPlaceholderLabel(region.label)
                                        ? region.label
                                        : "Browse title constellations" })] })] }), (0, jsx_runtime_1.jsxs)("div", { className: "map-controls", children: [(0, jsx_runtime_1.jsxs)("button", { type: "button", onClick: () => handleZoom(viewport.zoom - 0.22), disabled: !showRegion && !showNeighborhood, children: [(0, jsx_runtime_1.jsx)("span", { className: "zoom-icon", "aria-hidden": "true", children: (0, jsx_runtime_1.jsxs)("svg", { viewBox: "0 0 16 16", fill: "none", xmlns: "http://www.w3.org/2000/svg", children: [(0, jsx_runtime_1.jsx)("circle", { cx: "6.75", cy: "6.75", r: "4.75", stroke: "currentColor", strokeWidth: "1.4" }), (0, jsx_runtime_1.jsx)("path", { d: "M10.4 10.4L14 14", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" }), (0, jsx_runtime_1.jsx)("path", { d: "M4.8 6.75H8.7", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" })] }) }), (0, jsx_runtime_1.jsx)("span", { children: "Zoom out" })] }), (0, jsx_runtime_1.jsxs)("button", { type: "button", onClick: () => handleZoom(viewport.zoom + 0.22), disabled: !showRegion && !showNeighborhood, children: [(0, jsx_runtime_1.jsx)("span", { className: "zoom-icon", "aria-hidden": "true", children: (0, jsx_runtime_1.jsxs)("svg", { viewBox: "0 0 16 16", fill: "none", xmlns: "http://www.w3.org/2000/svg", children: [(0, jsx_runtime_1.jsx)("circle", { cx: "6.75", cy: "6.75", r: "4.75", stroke: "currentColor", strokeWidth: "1.4" }), (0, jsx_runtime_1.jsx)("path", { d: "M10.4 10.4L14 14", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" }), (0, jsx_runtime_1.jsx)("path", { d: "M6.75 4.8V8.7", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" }), (0, jsx_runtime_1.jsx)("path", { d: "M4.8 6.75H8.7", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round" })] }) }), (0, jsx_runtime_1.jsx)("span", { children: "Zoom in" })] })] }), !overview ? ((0, jsx_runtime_1.jsxs)("div", { className: "canvas-placeholder", children: [(0, jsx_runtime_1.jsx)("span", { children: "Atlas home" }), (0, jsx_runtime_1.jsx)("p", { children: "Loading the coarse atlas view." })] })) : null, overview && !showNeighborhood && !showRegion ? ((0, jsx_runtime_1.jsx)("div", { className: "map-tip", children: (0, jsx_runtime_1.jsx)("p", { children: "Open a constellation to enter its field." }) })) : null, showRegion && !showNeighborhood ? ((0, jsx_runtime_1.jsx)("div", { className: "map-tip", children: (0, jsx_runtime_1.jsx)("p", { children: "Open a title to enter its neighborhood." }) })) : null, showNeighborhood ? ((0, jsx_runtime_1.jsx)("div", { className: "map-tip", children: (0, jsx_runtime_1.jsx)("p", { children: "Zoom out to return to the field." }) })) : null, loading ? ((0, jsx_runtime_1.jsx)("div", { className: "map-overlay", children: (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("strong", { children: "Loading nearby titles" }), (0, jsx_runtime_1.jsx)("p", { children: "Keeping the current view in place." })] }) })) : null, !loading && pendingClusterId ? ((0, jsx_runtime_1.jsx)("div", { className: "map-overlay", children: (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("strong", { children: "Loading deeper atlas detail" }), (0, jsx_runtime_1.jsx)("p", { children: "Keeping the current view in place." })] }) })) : null] }));
}
