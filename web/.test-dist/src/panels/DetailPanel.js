"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.DetailPanel = DetailPanel;
const jsx_runtime_1 = require("react/jsx-runtime");
function isPlaceholderLabel(label) {
    if (!label) {
        return true;
    }
    const normalized = label.trim().toLowerCase();
    return normalized === "latin" || normalized === "unknown" || normalized === "other";
}
function DetailPanel({ region, neighborhood, status, message, onTitleSelect }) {
    const selectedTitle = neighborhood?.display_title ?? (region && !isPlaceholderLabel(region.label) ? region.label : "Atlas Overview");
    const selectedSubtitle = neighborhood?.original_title && neighborhood.original_title !== neighborhood.display_title
        ? neighborhood.original_title
        : null;
    const selectedMeta = neighborhood
        ? `${neighborhood.neighbors.length.toLocaleString()} related titles in view`
        : region
            ? `${region.node_count.toLocaleString()} titles gathered in this field`
            : "Major title constellations sized by cluster volume";
    const letterboxdUrl = neighborhood ? `https://letterboxd.com/tmdb/${neighborhood.tmdb_id}` : null;
    const nearbyItemsBase = neighborhood
        ? neighborhood.neighbors.map((neighbor) => ({
            id: neighbor.tmdb_id,
            title: neighbor.display_title,
            subtitle: neighbor.original_title !== neighbor.display_title ? neighbor.original_title : null,
        }))
        : region?.nodes.map((node) => ({
            id: node.tmdb_id,
            title: node.display_title,
            subtitle: node.original_title !== node.display_title ? node.original_title : null,
        })) ?? [];
    const nearbyItems = nearbyItemsBase;
    return ((0, jsx_runtime_1.jsxs)("section", { className: "detail-rail", children: [(0, jsx_runtime_1.jsxs)("section", { className: "panel-card detail-panel detail-selected-card", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Selected" }), (0, jsx_runtime_1.jsx)("p", { className: "detail-title", children: selectedTitle }), selectedSubtitle ? (0, jsx_runtime_1.jsx)("p", { className: "detail-subtitle", children: selectedSubtitle }) : null, (0, jsx_runtime_1.jsx)("p", { className: "detail-meta", children: selectedMeta }), letterboxdUrl ? ((0, jsx_runtime_1.jsx)("div", { className: "detail-actions", children: (0, jsx_runtime_1.jsx)("a", { className: "detail-link", href: letterboxdUrl, target: "_blank", rel: "noreferrer", children: "View on Letterboxd" }) })) : null, message ? (0, jsx_runtime_1.jsx)("p", { className: "detail-message", children: message }) : null, status === "loading-neighborhood" ? (0, jsx_runtime_1.jsx)("p", { className: "detail-note", children: "Loading nearby titles." }) : null, status === "loading-region" ? (0, jsx_runtime_1.jsx)("p", { className: "detail-note", children: "Loading deeper atlas detail." }) : null] }), region || neighborhood ? ((0, jsx_runtime_1.jsxs)("section", { className: "panel-card detail-panel detail-list-card", children: [(0, jsx_runtime_1.jsx)("h2", { children: neighborhood ? "Related Titles" : "Constellation Titles" }), (0, jsx_runtime_1.jsx)("ul", { className: "detail-list detail-list-scroll", children: nearbyItems.length > 0 ? (nearbyItems.map((item) => ((0, jsx_runtime_1.jsx)("li", { children: (0, jsx_runtime_1.jsx)("button", { type: "button", className: "detail-list-button", onClick: () => onTitleSelect(item.id), children: (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("strong", { children: item.title }), item.subtitle ? (0, jsx_runtime_1.jsx)("small", { children: item.subtitle }) : null] }) }) }, item.id)))) : ((0, jsx_runtime_1.jsx)("li", { className: "detail-empty", children: (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("strong", { children: "No titles loaded yet" }), (0, jsx_runtime_1.jsx)("small", { children: "Open a constellation to load titles." })] }) })) })] })) : null, (0, jsx_runtime_1.jsxs)("p", { className: "detail-credit", children: ["Made with love and TMDB data by", " ", (0, jsx_runtime_1.jsx)("a", { href: "https://github.com/MrDys", target: "_blank", rel: "noreferrer", children: "Sean Hannan" }), "."] })] }));
}
