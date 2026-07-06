# title-viz

Initial greenfield baseline for the movie title similarity atlas.

## Workspaces

- `web/` holds the static browser application.
- `pipeline/` holds the offline preprocessing pipeline.
- `artifacts/` holds generated stage outputs.

## Developer Commands

### Pipeline

Create the repo-local pipeline virtualenv and install dependencies:

```bash
cd pipeline
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest
```

Run the canonical ingest stage from the pipeline workspace:

```bash
cd pipeline
python3 -m ingest \
  --input ../movie_ids_07_03_2026.json \
  --output ../artifacts/pipeline/ingest/canonical-records.ndjson \
  --summary ../artifacts/pipeline/ingest/summary.json
```

Run the signature stage:

```bash
cd pipeline
.venv/bin/python -m signatures \
  --input ../artifacts/pipeline/ingest/canonical-records.ndjson \
  --output ../artifacts/pipeline/signatures/signatures.ndjson \
  --summary ../artifacts/pipeline/signatures/summary.json
```

Run the candidate stage:

```bash
cd pipeline
.venv/bin/python -m candidates \
  --input ../artifacts/pipeline/signatures/signatures.ndjson \
  --output ../artifacts/pipeline/candidates/candidates.ndjson \
  --summary ../artifacts/pipeline/candidates/summary.json
```

Run the exact-neighborhood stage:

```bash
cd pipeline
.venv/bin/python -m neighbors \
  --input ../artifacts/pipeline/candidates/candidates.ndjson \
  --output ../artifacts/pipeline/neighbors/neighbors.ndjson \
  --summary ../artifacts/pipeline/neighbors/summary.json
```

Run the layout stage:

```bash
cd pipeline
.venv/bin/python -m layout \
  --input ../artifacts/pipeline/neighbors/neighbors.ndjson \
  --output ../artifacts/pipeline/layout/layout.ndjson \
  --summary ../artifacts/pipeline/layout/summary.json
```

Package search-index artifacts:

```bash
cd pipeline
.venv/bin/python -m packaging \
  --family search-index \
  --input ../artifacts/pipeline/ingest/canonical-records.ndjson \
  --output ../artifacts/browser/search-index/search-index.json \
  --summary ../artifacts/browser/search-index/summary.json
```

Package multiscale atlas artifacts:

```bash
cd pipeline
.venv/bin/python -m packaging \
  --family multiscale-map \
  --input ../artifacts/pipeline/layout/layout.ndjson \
  --output ../artifacts/browser/multiscale-map \
  --summary ../artifacts/browser/multiscale-map/summary.json
```

Package exact-neighborhood artifacts:

```bash
cd pipeline
.venv/bin/python -m packaging \
  --family exact-neighborhood \
  --input ../artifacts/pipeline/neighbors/neighbors.ndjson \
  --output ../artifacts/browser/exact-neighborhood \
  --summary ../artifacts/browser/exact-neighborhood/summary.json
```

Run pipeline tests:

```bash
.venv/bin/python -m pytest tests
```

Run a staged release build with captured release metadata:

```bash
cd pipeline
.venv/bin/python -m release \
  --input ../movie_ids_07_03_2026.json \
  --output-root ../artifacts \
  --release-name full-catalog
```

### Browser

Install dependencies and start the static app:

```bash
cd web
npm install
npm run dev
```

Build the browser bundle:

```bash
cd web
npm run build
```

Build the GitHub Pages publishable output, including the runtime browser data bundle:

```bash
cd web
npm run build:pages
```

This produces a deployable static site in `web/dist/` and copies:

- `artifacts/release/latin-catalog/browser/multiscale-map/...`
- `artifacts/release/latin-catalog/browser/exact-neighborhood/...`

into:

- `web/dist/data/...`

for static hosting.

## GitHub Pages

Recommended repo shape:

- `main` contains source code only
- `gh-pages` contains the built static output from `web/dist`

Typical local publish flow:

```bash
cd web
npm run build:pages
```

Then publish `web/dist` to a `gh-pages` branch:

```bash
./scripts/publish-gh-pages.sh
```
