# Title Atlas UI Shell Spec

## Intent

This shell is the production interpretation of Prototype D after the explanatory and duplicative elements were removed.

The experience should feel like a calm, premium exploration surface for movie fans:

- the map is the product,
- visible Latin-script title constellations are the first payoff,
- the selected title is obvious,
- the nearby-titles rail supports exploration without competing with the map,
- the UI stays within the desktop viewport at all times.

## Layout

Desktop uses a two-column composition:

- Main map canvas: dominant width, visually atmospheric, occupies the left side.
- Detail rail: fixed-width right column for current selection and nearby titles.

The page is a single full-height surface:

- overall app height is `100vh`,
- the bottom zoom/control bar is always visible on desktop,
- the map consumes remaining vertical space above the bottom control bar,
- the nearby-titles list is the only primary scrolling area in the shell.

Mobile and narrower layouts may relax into normal document flow.

## Header

The header is restrained and functional:

- left: product name and one-line invitation,
- no primary search field in the shell,
- the invitation should frame the map as a place to browse, not a prompt to search before anything is visible,
- no duplicate selected-title status block,
- no fake desktop-app chrome.

## Map

The map is visually atmospheric but should not imply hidden meaning:

- background treatment is for mood only, not data encoding,
- titles are the primary structural marks,
- cluster haze stays subtle and mostly neutral,
- the selected node is the only strongly accented node,
- non-selected titles use one neutral family of treatments.

The selected node should be unmistakable through:

- slightly larger scale,
- stronger border and halo,
- stronger depth/shadow,
- typography weight increase.

## Right Rail

The right rail contains two cards:

1. Selected title card
2. Nearby titles card

Rules:

- the selected title card remains fixed in view on desktop,
- the nearby titles card occupies the remaining rail height,
- the titles list inside that card scrolls when necessary,
- avoid filler copy that restates what the UI already shows,
- titles are the priority; metadata is secondary and sparse.

## Copy

Copy should feel consumer-facing, not academic:

- no visible algorithm explanation,
- no hidden-meaning color coding,
- no “system teaching” language,
- no terms like “title pocket,” “semantic,” “outer link,” or similar invented metaphors.

Allowed framing:

- “Browse movie title constellations.”
- “Selected”
- “Nearby titles”

## Controls

The bottom control bar belongs to the map surface:

- zoom out button with icon,
- zoom in button with icon,
- optional center-selection control,
- buttons should feel quiet and premium, not utilitarian.

## Typography

Typography should feel deliberate and editorial-leaning:

- stronger scale for the selected title,
- tighter tracking on major headings,
- restrained uppercase labels for structural headings,
- muted support text,
- avoid dense explanatory paragraphs.

## Non-Goals

This shell does not introduce:

- posters,
- recommendation framing,
- extra metadata categories,
- multiple side rails,
- explanatory legends,
- desktop-app chrome,
- dynamic color categories without explicit user-facing meaning.
