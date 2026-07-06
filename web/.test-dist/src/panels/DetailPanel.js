"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.DetailPanel = DetailPanel;
const jsx_runtime_1 = require("react/jsx-runtime");
function DetailPanel({ region, neighborhood, status, message }) {
    const selectedTitle = neighborhood?.display_title ?? region?.label ?? "Constellations";
    const selectedMeta = neighborhood?.original_title && neighborhood.original_title !== neighborhood.display_title
        ? neighborhood.original_title
        : neighborhood
            ? "Selected from the atlas"
            : region
                ? "Latin-script title constellation"
                : "Open a constellation to start exploring";
    const nearbyItems = neighborhood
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
    return ((0, jsx_runtime_1.jsxs)("section", { className: "detail-rail", children: [(0, jsx_runtime_1.jsxs)("section", { className: "panel-card detail-panel detail-selected-card", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Selected" }), (0, jsx_runtime_1.jsx)("p", { className: "detail-title", children: selectedTitle }), (0, jsx_runtime_1.jsx)("p", { className: "detail-meta", children: selectedMeta }), message ? (0, jsx_runtime_1.jsx)("p", { className: "detail-message", children: message }) : null, status === "loading-neighborhood" ? (0, jsx_runtime_1.jsx)("p", { className: "detail-note", children: "Loading nearby titles." }) : null, status === "loading-region" ? (0, jsx_runtime_1.jsx)("p", { className: "detail-note", children: "Loading deeper atlas detail." }) : null] }), (0, jsx_runtime_1.jsxs)("section", { className: "panel-card detail-panel detail-list-card", children: [(0, jsx_runtime_1.jsx)("h2", { children: neighborhood ? "Nearby Titles" : region ? "Constellation Titles" : "Nearby Titles" }), (0, jsx_runtime_1.jsx)("ul", { className: "detail-list detail-list-scroll", children: nearbyItems.length > 0 ? (nearbyItems.map((item) => ((0, jsx_runtime_1.jsx)("li", { children: (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("strong", { children: item.title }), item.subtitle ? (0, jsx_runtime_1.jsx)("small", { children: item.subtitle }) : null] }) }, item.id)))) : ((0, jsx_runtime_1.jsx)("li", { className: "detail-empty", children: (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("strong", { children: "No titles loaded yet" }), (0, jsx_runtime_1.jsx)("small", { children: "Open a constellation to load nearby titles." })] }) })) })] })] }));
}
