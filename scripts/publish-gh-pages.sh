#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WEB_DIR="$ROOT_DIR/web"
DIST_DIR="$WEB_DIR/dist"
TMP_GIT_DIR="$(mktemp -d)"

cleanup() {
  rm -rf "$TMP_GIT_DIR"
  rm -rf "$DIST_DIR/.git"
}

trap cleanup EXIT

if ! git -C "$ROOT_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Run this script from a git repository."
  exit 1
fi

if ! git -C "$ROOT_DIR" remote get-url origin >/dev/null 2>&1; then
  echo "Git remote 'origin' is not configured."
  exit 1
fi

if [ "${SKIP_BUILD:-0}" != "1" ]; then
  cd "$WEB_DIR"
  npm run build:pages
fi

if [ ! -d "$DIST_DIR/data" ]; then
  echo "Expected Pages data bundle at $DIST_DIR/data but it was not created."
  exit 1
fi

REMOTE_URL="$(git -C "$ROOT_DIR" remote get-url origin)"

git init --separate-git-dir "$TMP_GIT_DIR" "$DIST_DIR" >/dev/null
git -C "$DIST_DIR" checkout -b gh-pages >/dev/null
git -C "$DIST_DIR" add .
git -C "$DIST_DIR" commit -m "Deploy GitHub Pages" >/dev/null
git -C "$DIST_DIR" remote add origin "$REMOTE_URL"
git -C "$DIST_DIR" push --force origin gh-pages

echo "Published $DIST_DIR to gh-pages."
