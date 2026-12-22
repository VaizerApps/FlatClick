#!/bin/bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$ROOT/build-appimage"
[ "$(uname -m)" = x86_64 ] || { echo "Ez a csomagoló x86_64 gépet igényel."; exit 1; }
for tool in python3 curl sha256sum; do
    command -v "$tool" >/dev/null || { echo "Hiányzó eszköz: $tool"; exit 1; }
done
mkdir -p "$BUILD/downloads"
python3 "$ROOT/packaging/fetch-tools.py" "$BUILD/downloads"
WORK="$(mktemp -d "$BUILD/work.XXXXXX")"
trap 'rm -rf -- "$WORK"' EXIT
chmod +x "$BUILD/downloads/python-base.AppImage" "$BUILD/downloads/appimagetool.AppImage"
(cd "$WORK" && "$BUILD/downloads/python-base.AppImage" --appimage-extract >/dev/null)
APP="$WORK/squashfs-root"
"$APP/AppRun" -m pip install --no-warn-script-location 'PySide6-Essentials==6.8.3'
rm -f "$APP/AppRun" "$APP/.DirIcon" "$APP/python.png" "$APP/python3.11.17.desktop"
cp "$ROOT/packaging/AppRun" "$APP/AppRun"
mkdir -p "$APP/usr/share/flatclick" "$APP/usr/lib/flatclick-xcb" "$WORK/debroot"
for package in "$BUILD"/downloads/*.deb; do python3 "$ROOT/packaging/extract-flatclick-deb.py" "$package" "$WORK/debroot"; done
cp -a "$WORK/debroot/usr/lib/x86_64-linux-gnu/"libxcb*.so* "$APP/usr/lib/flatclick-xcb/"
mkdir -p "$APP/usr/share/licenses/flatclick"
cp -a "$WORK/debroot/usr/share/doc" "$APP/usr/share/licenses/flatclick/xcb"
cp -a "$ROOT/packaging/licenses/." "$APP/usr/share/licenses/flatclick/"
cp "$ROOT"/{flatclick.py,flatclick_next.py,flatclick_final.py,flatclick_backend.py,flatpak_core.py,flatclick.svg,LICENSE} "$APP/usr/share/flatclick/"
cp "$ROOT"/{flatclick.desktop,flatclick.svg,flatclick.png} "$APP/"
ln -s flatclick.png "$APP/.DirIcon"
chmod -R a+rX "$APP"
chmod +x "$APP/AppRun"
(
    cd "$BUILD"
    relative_app="${APP#"$BUILD"/}"
    LC_ALL=C.UTF-8 ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 ./downloads/appimagetool.AppImage --runtime-file downloads/runtime-x86_64 --no-appstream "$relative_app" "FlatClick-1.0.0-x86_64.AppImage"
)
echo "Elkészült: $BUILD/FlatClick-1.0.0-x86_64.AppImage"
