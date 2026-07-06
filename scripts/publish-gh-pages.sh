#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WEB_DIR="$ROOT_DIR/web"
DIST_DIR="$WEB_DIR/dist"

if ! git -C "$ROOT_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Run this script from a git repository."
  exit 1
fi

if ! git -C "$ROOT_DIR" remote get-url origin >/dev/null 2>&1; then
  echo "Git remote 'origin' is not configured."
  exit 1
fi

cd "$WEB_DIR"
npm run build:pages

if [ ! -d "$DIST_DIR/data" ]; then
  echo "Expected Pages data bundle at $DIST_DIR/data but it was not created."
  exit 1
fi

REMOTE_URL="$(git -C "$ROOT_DIR" remote get-url origin)"
TEMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TEMP_DIR"' EXIT

cp -R "$DIST_DIR"/. "$TEMP_DIR"/

git -C "$TEMP_DIR" init
git -C "$TEMP_DIR" checkout -b gh-pages
git -C "$TEMP_DIR" add .
git -C "$TEMP_DIR" commit -m "Deploy GitHub Pages"
git -C "$TEMP_DIR" remote add origin "$REMOTE_URL"
git -C "$TEMP_DIR" push --force origin gh-pages

echo "Published $DIST_DIR to gh-pages."
