#!/usr/bin/env bash
# Export the KiCad projects, build the site and publish dist/ to the gh-pages
# branch, which GitHub Pages serves.
#
#   tools/deploy.sh            export + build + publish
#   SKIP_EXPORT=1 tools/deploy.sh   reuse the files already in public/p/
#
# Machine-specific settings (KICAD_CLI, PYTHON, extra PATH for node) go in
# .deploy.env at the repository root; it is git-ignored. Example:
#   KICAD_CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
#   PYTHON=/path/to/python3-with-Pillow
#   PATH=/path/to/node/bin:$PATH
#   PUPPETEER_DIR=/path/with/node_modules/puppeteer-core   CHROME=/path/to/chrome   FFMPEG=/path/to/ffmpeg
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
[ -f .deploy.env ] && set -a && . ./.deploy.env && set +a

REMOTE=${DEPLOY_REMOTE:-origin}
BRANCH=${DEPLOY_BRANCH:-gh-pages}
REMOTE_URL=$(git remote get-url "$REMOTE")

# github.com/<owner>/<repo> -> https://<owner>.github.io/<repo>/
slug=$(printf '%s' "$REMOTE_URL" | sed -E 's#^(https://|git@)github\.com[:/]##; s#\.git$##')
owner=$(printf '%s' "${slug%%/*}" | tr '[:upper:]' '[:lower:]')
repo=${slug#*/}
if [ -z "${SITE_BASE:-}" ]; then
  if [ "$(printf '%s' "$repo" | tr '[:upper:]' '[:lower:]')" = "$owner.github.io" ]; then
    SITE_BASE=/
  else
    SITE_BASE=/$repo/
  fi
fi
SITE_URL=${SITE_URL:-https://$owner.github.io}
export SITE_URL SITE_BASE

command -v npm >/dev/null || { echo "npm not found: add node to PATH (or to .deploy.env)" >&2; exit 1; }

if [ "${SKIP_EXPORT:-0}" != 1 ]; then
  echo "== Exporting KiCad projects"
  "${PYTHON:-python3}" tools/export_kicad.py
fi
[ -d public/p ] || { echo "public/p/ is missing: run the export first" >&2; exit 1; }

# Turning-board videos for the home page (optional: needs puppeteer-core, Chrome and ffmpeg)
if [ -n "${PUPPETEER_DIR:-}" ] && [ -n "${CHROME:-}" ]; then
  echo "== Board videos"
  node tools/make_loop.mjs
else
  echo "== Board videos skipped (set PUPPETEER_DIR and CHROME to make them)"
fi

echo "== Building for $SITE_URL$SITE_BASE"
[ -d node_modules ] || npm ci
npm run build
touch dist/.nojekyll   # keep _astro/ (Jekyll would drop folders starting with _)

rev=$(git rev-parse --short HEAD)
git diff --quiet HEAD -- . || rev="$rev+local changes"

echo "== Publishing dist/ to $REMOTE/$BRANCH"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R dist/. "$tmp/"
git -C "$tmp" init -q -b "$BRANCH"
git -C "$tmp" config user.name "$(git config user.name)"
git -C "$tmp" config user.email "$(git config user.email)"
git -C "$tmp" add -A
git -C "$tmp" commit -q -m "Site build from main@$rev"
git -C "$tmp" push -q --force "$REMOTE_URL" "$BRANCH:$BRANCH"

echo "Published. GitHub Pages updates in about a minute: $SITE_URL$SITE_BASE"
