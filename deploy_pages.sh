#!/usr/bin/env bash
# Export the latest data, build the static site, and publish it to the gh-pages branch.
set -euo pipefail
cd "$(dirname "$0")"

backend/.venv/bin/python backend/scripts/export_static.py --db-path backend/data/db.sqlite

cd frontend
VITE_STATIC_DATA=1 PAGES_BASE=/ccp-ai-tracker/ npm run build
cd ..

TMP=$(mktemp -d)
git worktree add --detach "$TMP" >/dev/null
(
  cd "$TMP"
  git checkout --orphan gh-pages
  git rm -rfq .
  cp -R "$OLDPWD/frontend/dist/." .
  touch .nojekyll
  git add -A
  git commit -qm "Publish static site $(date +%Y-%m-%d)"
  git push -f origin gh-pages
)
git worktree remove --force "$TMP"
echo "Published: https://nathanpljohnson.github.io/ccp-ai-tracker/"
