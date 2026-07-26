#!/usr/bin/env bash
# Publish build/coach.html to GitHub Pages.
#
#   bash scripts/publish.sh [path/to/coach.html]
#
# First run creates a public repo with a random suffix and remembers the name in
# .coach-publish. Every later run pushes to that same repo.
#
# The URL is deliberately sticky. Once the page is on someone's home screen, the
# icon points at that URL forever - publishing somewhere new leaves them opening
# a stale page with no error to tell them. So this script will not pick a new
# name once one exists.
set -euo pipefail
cd "$(dirname "$0")/.."

SRC="${1:-build/coach.html}"
STATE=".coach-publish"

[ -f "$SRC" ] || { echo "No page at $SRC - run scripts/build.py first."; exit 1; }

if ! command -v gh >/dev/null 2>&1; then
  cat <<EOF
The GitHub CLI (gh) is not installed, so this script cannot publish for you.

Your page is ready at: $SRC

It is a single self-contained file. Upload it to any static host - Netlify drop,
Cloudflare Pages, an S3 bucket - or just open it locally. See references/publish.md.
EOF
  exit 0
fi

if ! gh auth status >/dev/null 2>&1; then
  echo "gh is installed but not logged in. Run: gh auth login"
  exit 1
fi

if [ -f "$STATE" ]; then
  REPO=$(cat "$STATE")
  echo "Publishing to the existing repo: $REPO"
else
  SUFFIX=$(LC_ALL=C tr -dc 'a-f0-9' </dev/urandom | head -c 8)
  REPO="$(gh api user --jq .login)/coach-cards-$SUFFIX"
  echo "Creating $REPO (public)."
  echo "This URL is permanent - it is what your home-screen icon will point at."
  gh repo create "$REPO" --public --description "Personal training cards" >/dev/null
  echo "$REPO" > "$STATE"
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
git clone -q "https://github.com/$REPO.git" "$WORK" 2>/dev/null || {
  git -C "$WORK" init -q
  git -C "$WORK" remote add origin "https://github.com/$REPO.git"
}
cp "$SRC" "$WORK/index.html"

if git -C "$WORK" diff --quiet 2>/dev/null && \
   [ -z "$(git -C "$WORK" status --porcelain)" ]; then
  echo "No change since the last publish."
  exit 0
fi

git -C "$WORK" add index.html
git -C "$WORK" commit -q -m "Update training cards ($(date +%Y-%m-%d))"
BRANCH=$(git -C "$WORK" symbolic-ref --short HEAD)
git -C "$WORK" push -q origin "$BRANCH"

gh api -X POST "repos/$REPO/pages" -f "source[branch]=$BRANCH" -f "source[path]=/" \
  >/dev/null 2>&1 || true   # already enabled on later runs

echo
echo "Published: https://$(echo "$REPO" | cut -d/ -f1).github.io/$(echo "$REPO" | cut -d/ -f2)/"
echo "First deploy takes a minute or two. Then: Share -> Add to Home Screen."
