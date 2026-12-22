# FlatClick

Grafikus Flatpak-kezelő Linuxra. Készítette Vaizer Ákos.

- [Honlap](https://VaizerApps.github.io/FlatClick/)
- [Kiadások](https://github.com/VaizerApps/FlatClick/releases)

## Forrásból indítás

Szükséges a Python 3, PySide6 és a Flatpak parancssori program.

```bash
python3 flatclick_next.py
```

## AppImage építése

A csomagoláshoz szükséges eszközöket a `packaging/build-appimage.sh`
használja. A build internetkapcsolatot igényel.

```bash
bash packaging/build-appimage.sh
```
