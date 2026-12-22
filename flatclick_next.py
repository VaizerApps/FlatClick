#!/usr/bin/env python3
import os
import re
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QDialog, QLabel, QMessageBox,
    QPushButton, QVBoxLayout
)

import flatclick
from flatpak_core import normalize_ref, scope_option, valid_ref

Base = getattr(
    flatclick, "CompactFlatClick",
    getattr(flatclick, "EnhancedFlatClick", flatclick.FlatClick)
)


class ReleaseFlatClick(Base):
    def check_updates(self):
        if not self.rows:
            self.status.setText("Nincs telepített alkalmazás.")
            return

        scopes = sorted({row[3] for row in self.rows})
        jobs = [
            (
                ["remote-ls", scope_option(scope), "--updates",
                 "--app", "--columns=ref:f,version:f"],
                "Frissítések keresése…"
            )
            for scope in scopes
        ]
        self.queue(jobs, lambda results: self.version_results(scopes, results))

    def version_results(self, scopes, results):
        versions = {}
        converted = []

        for scope, (args, code, output, error) in zip(scopes, results):
            refs = []

            for line in output.splitlines():
                fields = line.split("\t", 1)
                ref = normalize_ref(fields[0].strip())

                if valid_ref(ref):
                    refs.append(ref)
                    if len(fields) == 2 and fields[1].strip():
                        versions[(ref, scope)] = fields[1].strip()

            converted.append((args, code, "\n".join(refs), error))

        self.available_versions = (
            versions if all(r[1] == 0 for r in results) else {}
        )
        self.updates_found(scopes, converted)

    def render(self):
        super().render()

        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            row = item.data(0, Qt.ItemDataRole.UserRole)

            if not row:
                continue

            key = (row[1], row[3])
            version = getattr(self, "available_versions", {}).get(key)
            card = self.tree.itemWidget(item, 0)

            if card and key in self.updates and version:
                for label in card.findChildren(QLabel):
                    if label.text().startswith("Verzió:"):
                        label.setText(f"{row[2] or '—'} → {version}")
                        label.setToolTip("Telepített → elérhető verzió")

    def read_stdout(self):
        previous = len(self.stdout)
        super().read_stdout()

        dialog = getattr(self, "operation_dialog", None)
        if dialog is None or len(self.stdout) == previous:
            return

        tail = self.stdout[max(0, previous - 8):]
        values = re.findall(r"(?<!\d)(\d{1,3})%", tail)

        if values and 0 <= int(values[-1]) <= 100:
            percent = int(values[-1])
            dialog.bar.setRange(0, 100)
            dialog.bar.setValue(percent)

            for label in dialog.findChildren(QLabel):
                if label.objectName() == "opDesc":
                    label.setText(f"Aktuális lépés · {percent}%")
                    break

    def next_job(self):
        dialog = getattr(self, "operation_dialog", None)
        if dialog is not None and self.jobs:
            dialog.bar.setRange(0, 0)
        super().next_job()

    def navigate(self, key):
        if key != "settings":
            return super().navigate(key)

        dialog = QDialog(self)
        dialog.setWindowTitle("Beállítások")
        layout = QVBoxLayout(dialog)

        theme = QPushButton("Sötét téma" if self.light else "Világos téma")

        def change_theme():
            self.light = not self.light
            self.settings.setValue(
                "theme", "light" if self.light else "dark"
            )
            self.apply_theme()
            theme.setText("Sötét téma" if self.light else "Világos téma")

        theme.clicked.connect(change_theme)
        layout.addWidget(theme)

        local = QPushButton("Helyi .flatpak fájl telepítése…")
        local.clicked.connect(lambda: (dialog.accept(), self.install_file()))
        layout.addWidget(local)

        integrate = QPushButton("AppImage hozzáadása az alkalmazásmenühöz")
        integrate.setEnabled(bool(os.environ.get("APPIMAGE")))
        integrate.clicked.connect(self.integrate_appimage)
        layout.addWidget(integrate)

        close = QPushButton("Bezárás")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()

    def integrate_appimage(self):
        try:
            image = Path(os.environ["APPIMAGE"]).resolve(strict=True)
            data = Path(os.environ.get(
                "XDG_DATA_HOME", str(Path.home() / ".local/share")
            ))
            icons = data / "icons/hicolor/256x256/apps"
            apps = data / "applications"

            candidates = [
                Path(os.environ.get("APPDIR", "")) / "flatclick.png",
                Path(__file__).with_name("flatclick.png")
            ]
            icon_file = next((p for p in candidates if p.is_file()), None)

            if icon_file is None:
                raise FileNotFoundError("A FlatClick PNG ikon nem található.")

            icons.mkdir(parents=True, exist_ok=True)
            apps.mkdir(parents=True, exist_ok=True)
            shutil.copy2(icon_file, icons / "org.flatclick.FlatClick.png")

            slash = chr(92)
            arg = str(image).replace("%", "%%")
            for char in (slash, '"', chr(96), "$"):
                arg = arg.replace(char, slash + char)
            arg = arg.replace(slash, slash + slash)

            entry = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=FlatClick\n"
                "Comment=Grafikus Flatpak-kezelő\n"
                f'Exec="{arg}"\n'
                "Icon=org.flatclick.FlatClick\n"
                "Terminal=false\n"
                "Categories=System;Settings;\n"
            )

            (apps / "org.flatclick.FlatClick.desktop").write_text(
                entry, encoding="utf-8"
            )
            QMessageBox.information(
                self, "FlatClick", "Az alkalmazásmenü bejegyzése elkészült."
            )
        except (OSError, KeyError) as error:
            QMessageBox.warning(self, "Menüintegráció", str(error))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("FlatClick")
    window = ReleaseFlatClick()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
