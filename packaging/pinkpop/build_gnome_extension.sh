#!/usr/bin/env bash
# Pack the PinkPop MENTE GNOME Shell extension into
# dist/pinkpop-mente@pinkpop.os.shell-extension.zip (the layout
# `gnome-extensions install` expects).
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
UUID=pinkpop-mente@pinkpop.os
SRC=$REPO/desktop/gnome-shell/$UUID
OUT=$REPO/dist
ZIP=$OUT/$UUID.shell-extension.zip
FILES=(metadata.json extension.js http.js view.js stylesheet.css)

mkdir -p "$OUT"
rm -f "$ZIP"
(cd "$SRC" && python3 -m zipfile -c "$ZIP" "${FILES[@]}")
echo "built $ZIP"
