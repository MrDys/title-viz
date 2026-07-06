# Web App Data Configuration

The app bundle and the generated movie-title artifacts are deployed separately.

## Build

`npm run build` only builds the application shell. It does not copy `multiscale-map` or `exact-neighborhood` into `dist/`.

## Artifact Base URL

The app fetches data from `window.__TITLE_VIZ_ARTIFACT_BASE_URL__`.

- Default when unset: `document.baseURI + "data"`
- Example local value: `/data`
- Example GitHub Pages value: `/title-viz/data`
- Example external host: `https://example.com/title-viz-data`

Set the override in [public/config.js](/Users/seanhannanpersonal/title-viz/web/public/config.js:1):

```js
window.__TITLE_VIZ_ARTIFACT_BASE_URL__ = "/title-viz/data";
```

The configured path must expose these directories:

- `multiscale-map/`
- `exact-neighborhood/`

Those directories should come from `artifacts/release/<release-name>/browser/`.
