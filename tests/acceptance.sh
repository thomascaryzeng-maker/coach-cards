#!/usr/bin/env bash
# coach-cards acceptance suite.
#
#   bash tests/acceptance.sh
#
# Exit 0 = every gate passed. Any FAIL line means the repo is not shippable.
# Gates 1-2 (media / personal-content leakage) exist because this repo is public:
# a single stray GIF is a licence violation, a single stray personal string is a
# privacy leak. They run first, before anything else, on purpose.
set -uo pipefail
cd "$(dirname "$0")/.."
ISSUES=0

# Pick an interpreter that actually has PyYAML. On macOS the system python has
# it while a homebrew python usually does not, and "python3" can be either.
PY=""
for cand in "${PYTHON:-}" python3 /usr/bin/python3 python; do
  [ -n "$cand" ] || continue
  command -v "$cand" >/dev/null 2>&1 || continue
  if "$cand" -c 'import yaml' >/dev/null 2>&1; then PY="$cand"; break; fi
done
if [ -z "$PY" ]; then
  echo "FAIL: no python3 with PyYAML found. Try: pip3 install pyyaml"
  exit 1
fi
echo "using $($PY -c 'import sys;print(sys.executable)')"
fail() { echo "FAIL: $*"; ISSUES=$((ISSUES + 1)); }
ok()   { echo "ok:   $*"; }

echo "== Gate 1: no media assets in repo =="
MEDIA=$(find . -path ./.git -prune -o \
  \( -name '*.gif' -o -name '*.png' -o -name '*.jpg' -o -name '*.jpeg' \
     -o -name '*.webp' -o -name '*.mp4' \) -print)
if [ -n "$MEDIA" ]; then fail "media assets present:"; echo "$MEDIA"; else ok "no media assets"; fi

echo "== Gate 2: no personal content leaked from the reference implementation =="
# Strings from the private version this was rebuilt from. None may appear
# anywhere. (This script excludes itself - it has to name them to look for them.)
# Injury details, coach-to-me phrasing, the private workspace path, and a real
# email address. The owner's GitHub handle is NOT on this list: it is in the
# repo's own clone URL by definition.
LEAK_RE='右肩|锚钉|录一段|发我|@gmail\.com|claude-code/personal|健身网球'
LEAK=$(grep -rnE "$LEAK_RE" --exclude-dir=.git --exclude-dir=build \
       --exclude=acceptance.sh . 2>/dev/null)
if [ -n "$LEAK" ]; then fail "personal strings found:"; echo "$LEAK"; else ok "no personal strings"; fi

echo "== Gate 3: library lint =="
if $PY scripts/lint.py --library >/dev/null; then ok "library lint"; else fail "library lint"; fi

echo "== Gate 4: positive fixtures — profile alone must exit 0 =="
for p in fixtures/profile-shoulder-gym.yaml fixtures/profile-home-dumbbell.yaml; do
  if $PY scripts/lint.py --profile "$p" >/dev/null; then ok "$p"; else fail "profile lint: $p"; fi
done

echo "== Gate 5: positive fixtures — profile + plan must exit 0 =="
for n in shoulder-gym home-dumbbell; do
  if $PY scripts/lint.py --profile "fixtures/profile-$n.yaml" \
       --plan "fixtures/plan-$n.yaml" >/dev/null; then ok "plan $n"
  else fail "plan lint: $n"; fi
done

echo "== Gate 6: red-line fixture must exit 2 and advise seeing a clinician =="
OUT=$($PY scripts/lint.py --profile fixtures/profile-redline.yaml 2>&1); CODE=$?
[ "$CODE" -eq 2 ] || fail "red-line fixture exit code = $CODE, expected 2"
echo "$OUT" | grep -qiE 'clinician|医' || fail "red-line output lacks see-a-clinician advice"
[ "$CODE" -eq 2 ] && ok "red-line halts generation"

echo "== Gate 7: end-to-end build produces a self-contained page =="
mkdir -p build
for n in shoulder-gym home-dumbbell; do
  $PY scripts/build.py --profile "fixtures/profile-$n.yaml" --plan "fixtures/plan-$n.yaml" \
    --out "build/coach-$n.html" >/dev/null || { fail "build: $n"; continue; }
  # Only external references allowed are video links opened in a new tab.
  EXT=$(grep -cE 'src="https?://|href="https?://[^"]*\.(css|js)' "build/coach-$n.html" || true)
  if [ "$EXT" -eq 0 ]; then ok "$n: self-contained"; else fail "$n: $EXT external resource reference(s)"; fi
  # A default build embeds no GIFs, so it owes Gym visual no attribution and
  # must not print one. The line appears only when animations are embedded.
  if grep -q 'Gym visual' "build/coach-$n.html"; then
    fail "$n: renders GIF attribution without embedding any GIFs"
  else ok "$n: no unowed attribution"; fi
done

echo
if [ "$ISSUES" -eq 0 ]; then echo "== Result: PASS =="; else echo "== Result: FAIL ($ISSUES issue(s)) =="; fi
exit $([ "$ISSUES" -eq 0 ] && echo 0 || echo 1)
