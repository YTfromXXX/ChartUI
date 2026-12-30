#!/usr/bin/env bash
# Builds nurse_station_export.tgz: only what the SUPERGENESIS repository needs (nurse_station/ plus its workflow). No keys, no generated addresses.
#   bash tools/make_nurse_export.sh [out.tgz]
# Then, in a clone of SUPERGENESIS-xlv/ChartUI-G-s-_NurseStation on YOUR machine:
#   tar -xzf nurse_station_export.tgz && cat .gitignore.nurse-snippet >> .gitignore && rm .gitignore.nurse-snippet && git add -A && git commit && git push
set -euo pipefail
export COPYFILE_DISABLE=1
cd "$(dirname "$0")/.."
OUT="${1:-nurse_station_export.tgz}"
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT";; esac
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
git ls-files -- nurse_station | tar -cf - -T - | tar -xf - -C "$STAGE"
mkdir -p "$STAGE/.github/workflows"
cp nurse_station/github/nurse_station.yml "$STAGE/.github/workflows/nurse_station.yml"
rm -rf "$STAGE/nurse_station/github"
printf 'chartui_local/\nitems.local.json\nnurse_station/responses/\n' > "$STAGE/.gitignore.nurse-snippet"
tar -C "$STAGE" -czf "$OUT" .
echo "wrote $OUT"
echo "files : $(tar -tzf "$OUT" | grep -vc '/$')"
if command -v sha256sum >/dev/null 2>&1; then H="$(sha256sum "$OUT" | cut -d' ' -f1)"; else H="$(shasum -a 256 "$OUT" | cut -d' ' -f1)"; fi
echo "sha256: $H"
