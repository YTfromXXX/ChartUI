#!/usr/bin/env bash
# Build dist/pinkpop-cure-oracle_<version>_all.deb from this repository.
#
#   packaging/pinkpop/build_deb.sh            # version 0.1.0+cure.s1.r57
#   PINKPOP_DEB_VERSION=0.1.1+cure.s1.r58 packaging/pinkpop/build_deb.sh
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
VERSION=${PINKPOP_DEB_VERSION:-0.1.0+cure.s1.r57}
PKG=pinkpop-cure-oracle
OUT=$REPO/dist
STAGE=$(mktemp -d)
chmod 0755 "$STAGE"
trap 'rm -rf "$STAGE"' EXIT

copy_tree() {  # copy a Python package without caches
    mkdir -p "$2"
    (cd "$1" && find . -type f ! -path '*/__pycache__/*' ! -name '*.pyc' -print0 \
        | xargs -0 -I{} install -D -m 0644 {} "$2/{}")
}

# Application code: the paths listed in app-files.txt
grep -v -e '^#' -e '^[[:space:]]*$' "$HERE/app-files.txt" | while read -r rel; do
    if [ -d "$REPO/$rel" ]; then
        copy_tree "$REPO/$rel" "$STAGE/opt/pinkpop/app/$rel"
    else
        install -D -m 0644 "$REPO/$rel" "$STAGE/opt/pinkpop/app/$rel"
    fi
done
install -D -m 0644 "$HERE/requirements-pinkpop.txt" "$STAGE/opt/pinkpop/requirements-pinkpop.txt"

# System integration
install -D -m 0644 "$HERE/systemd/cure-oracle.service" "$STAGE/lib/systemd/system/cure-oracle.service"
install -D -m 0644 "$HERE/sysusers.d/pinkpop-cure-oracle.conf" "$STAGE/usr/lib/sysusers.d/pinkpop-cure-oracle.conf"
install -D -m 0644 "$HERE/cure-oracle.env.example" "$STAGE/usr/share/doc/$PKG/cure-oracle.env.example"
install -D -m 0644 "$HERE/README.md" "$STAGE/usr/share/doc/$PKG/README.md"
install -D -m 0644 "$HERE/applications/pinkpop-ppc-launcher.desktop" \
    "$STAGE/usr/share/applications/pinkpop-ppc-launcher.desktop"

# Control files
mkdir -p "$STAGE/DEBIAN"
sed "s/@VERSION@/$VERSION/" "$HERE/debian/control.in" > "$STAGE/DEBIAN/control"
for script in postinst prerm postrm; do
    install -m 0755 "$HERE/debian/$script" "$STAGE/DEBIAN/$script"
done

mkdir -p "$OUT"
dpkg-deb --root-owner-group --build "$STAGE" "$OUT/${PKG}_${VERSION}_all.deb"
echo "built $OUT/${PKG}_${VERSION}_all.deb"
