#!/usr/bin/env python3
"""FlatClick – graphical Flatpak manager."""
import os
import shutil
import sys
from pathlib import Path
from PySide6.QtCore import QByteArray, QProcess, QProcessEnvironment, QSettings, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (QApplication, QButtonGroup, QDialog, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)
from flatclick_backend import Manager
from flatpak_core import flathub_id, valid_ref

PATHS = {
 'cube': '<path d="M12 2 21 7v10l-9 5-9-5V7z M3 7l9 5 9-5 M12 12v10"/>',
 'home': '<path d="m3 11 9-8 9 8 M5 10v11h14V10 M9 21v-7h6v7"/>',
 'search': '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
 'download': '<path d="M12 3v12 m-5-5 5 5 5-5 M4 16v5h16v-5"/>',
 'layers': '<path d="m3 8 9-5 9 5-9 5z M3 12l9 5 9-5 M3 16l9 5 9-5"/>',
 'refresh': '<path d="M20 8a8 8 0 0 0-14-2L3 9 M3 4v5h5 M4 16a8 8 0 0 0 14 2l3-3 M21 20v-5h-5"/>',
 'settings': '<circle cx="12" cy="12" r="4"/><path d="M12 2v3 M12 19v3 M2 12h3 M19 12h3 M5 5l2 2 M17 17l2 2 M19 5l-2 2 M7 17l-2 2"/>',
 'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v6 M12 7v1"/>',
 'paste': '<path d="M8 5H5v16h14V5h-3 M9 3h6v4H9z"/>',
 'link': '<path d="m9 15 6-6 M8 17l-1 1a4 4 0 0 1-6-6l4-4a4 4 0 0 1 6 0 M16 7l1-1a4 4 0 0 1 6 6l-4 4a4 4 0 0 1-6 0"/>',
 'check': '<circle cx="12" cy="12" r="9"/><path d="m7 12 3 3 7-7"/>',
 'launch': '<path d="M13 4h7v7 M20 4l-10 10 M10 5H4v15h15v-6"/>',
 'dots': '<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>'
}

def icon(name, color='#8fa9bb', size=22):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24">'
           f'<g fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
           + PATHS[name] + '</g></svg>')
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    renderer.render(painter)
    painter.end()
    return QIcon(pix)

DARK = """
QMainWindow, QWidget#root, QWidget#content, QWidget#rows { background:#101c25; color:#e7f1f7; }
QWidget { font-size:14px; color:#e7f1f7; }
QFrame#rail { background:#15232d; border-right:1px solid #293d4b; }
QFrame#card, QFrame#appRow { background:#1b2b37; border:1px solid #304554; border-radius:12px; }
QFrame#appRow[active="true"] { border:1px solid #14c8d2; }
QFrame#footer { background:#15232d; border-top:1px solid #293d4b; }
QLabel#brand { font-size:23px; font-weight:700; color:#f1f7fb; }
QLabel#heading { font-size:27px; font-weight:700; color:#f1f7fb; }
QLabel#section { font-size:19px; font-weight:650; }
QLabel#appName { font-size:16px; font-weight:650; }
QLabel#muted { color:#a0b5c5; font-size:13px; }
QLabel#good { color:#56d69c; font-size:13px; }
QLabel#accent { color:#20d4df; }
QPushButton { background:#223542; border:1px solid #395364; border-radius:8px; padding:9px 14px; }
QPushButton:hover { background:#294453; border-color:#4f7889; }
QPushButton:disabled { color:#718694; background:#1a2934; border-color:#2b3c48; }
QPushButton#primary { background:#14c8d2; color:#09232a; border:1px solid #14c8d2; font-weight:700; }
QPushButton#primary:hover { background:#52e0e6; }
QPushButton#primary:disabled { background:#24414a; color:#829ba4; border-color:#35505b; }
QPushButton#nav { background:transparent; border:0; text-align:left; padding:11px 12px; border-radius:8px; }
QPushButton#nav:hover { background:#203641; }
QPushButton#nav:checked { background:#075761; color:#d5ffff; font-weight:650; }
QPushButton#tool { padding:6px; background:transparent; border:1px solid #395364; }
QLineEdit, QPlainTextEdit { background:#101c25; border:1px solid #3a5262; border-radius:8px; padding:9px; selection-background-color:#087681; }
QLineEdit:focus { border-color:#14c8d2; }
QTreeWidget { background:transparent; border:0; outline:0; }
QTreeWidget::item { border:0; padding:0; }
QProgressBar { background:#263c49; border:0; border-radius:3px; max-height:5px; }
QProgressBar::chunk { background:#14c8d2; border-radius:3px; }
QMenu { background:#1b2b37; color:#e7f1f7; border:1px solid #395364; padding:5px; }
QMenu::item { padding:8px 18px; }
QMenu::item:selected { background:#075761; }
"""
LIGHT = """
QMainWindow, QWidget#root, QWidget#content, QWidget#rows { background:#eef4f7; color:#183140; }
QWidget { color:#183140; }
QFrame#rail, QFrame#appRow[active="true"] { border:1px solid #14c8d2; }
QFrame#footer { background:#e0ebf0; border-color:#b9cdd7; }
QFrame#card, QFrame#appRow { background:#ffffff; border:1px solid #c5d6df; border-radius:12px; }
QLabel#brand, QLabel#heading { color:#153141; }
QLabel#muted { color:#526d7d; }
QLabel#good { color:#167447; }
QLabel#accent { color:#007e89; }
QPushButton { background:#e0edf3; border-color:#b4cad6; }
QPushButton:hover { background:#cde4ed; }
QPushButton#nav:checked { background:#b3e4e8; color:#075761; }
QPushButton#nav:hover { background:#cce1e9; }
QPushButton#primary { background:#14c8d2; color:#09232a; }
QLineEdit, QPlainTextEdit { background:white; border-color:#b4cad6; }
QTreeWidget { background:transparent; }
QMenu { background:white; color:#183140; }
QMenu::item:selected { background:#b3e4e8; }
"""

def label(text, style=None):
    w = QLabel(text)
    w.setTextFormat(Qt.TextFormat.PlainText)
    if style:
        w.setObjectName(style)
    return w

def button(text, glyph=None, style=None):
    b = QPushButton(text)
    if style:
        b.setObjectName(style)
    if glyph:
        b.setIcon(icon(glyph, '#20cbd6' if style == 'primary' else '#8fa9bb'))
    return b


class OperationDialog(QDialog):
    def __init__(self, parent, title, description):
        super().__init__(parent)

        self.setWindowTitle("FlatClick")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint
        )
        self.setFixedSize(370, 158)

        self.setStyleSheet(
            "QDialog {background:#162630;}"
            "QLabel {color:#e7f1f7; border:0;}"
            "QLabel#opTitle {font-size:18px; font-weight:700;}"
            "QLabel#opDesc {font-size:13px; color:#a0b5c5;}"
            "QProgressBar {background:#263e4c; border:0;"
            "border-radius:5px; max-height:9px;}"
            "QProgressBar::chunk {background:#14c8d2;"
            "border-radius:5px;}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 20)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(14)

        mark = QLabel()
        mark.setPixmap(icon("cube", "#20d4df", 42).pixmap(42, 42))
        header.addWidget(mark)

        words = QVBoxLayout()
        words.setSpacing(3)

        heading = QLabel(title)
        heading.setObjectName("opTitle")
        words.addWidget(heading)

        detail = QLabel(description)
        detail.setObjectName("opDesc")
        detail.setWordWrap(True)
        words.addWidget(detail)

        header.addLayout(words, 1)
        layout.addLayout(header)

        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.setTextVisible(False)
        layout.addWidget(self.bar)

        note = QLabel("Kérlek, várd meg a művelet végét.")
        note.setObjectName("opDesc")
        layout.addWidget(note)

    def reject(self):
        pass

    def closeEvent(self, event):
        event.ignore()


class FlatClick(Manager):
    def __init__(self):
        QMainWindow.__init__(self)
        self.setWindowTitle('FlatClick – Flatpak-kezelő')
        self.setWindowIcon(icon('cube', '#14c8d2', 32))
        self.resize(1060, 700)
        self.setMinimumSize(780, 500)
        self.flatpak = shutil.which('flatpak')
        self.busy = False
        self.rows, self.jobs = [], []
        self.updates = set()
        self.checked = False
        self.current = None
        self.stdout = self.stderr = ''
        self.failed_start = False
        self.page = 'overview'
        self.settings = QSettings('FlatClick', 'FlatClick')
        self.light = self.settings.value('theme', 'dark') == 'light'
        self.proc = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert('LC_ALL', 'C')
        if os.environ.get('FLATCLICK_APPIMAGE'):
            original = os.environ.get('FLATCLICK_HOST_LD_LIBRARY_PATH', '')
            if original:
                env.insert('LD_LIBRARY_PATH', original)
            else:
                env.remove('LD_LIBRARY_PATH')
            for key in ('APPDIR', 'APPIMAGE', 'ARGV0', 'FLATCLICK_APPIMAGE',
                        'FLATCLICK_HOST_LD_LIBRARY_PATH'):
                env.remove(key)
        self.proc.setProcessEnvironment(env)
        self.proc.readyReadStandardOutput.connect(self.read_stdout)
        self.proc.readyReadStandardError.connect(self.read_stderr)
        self.proc.finished.connect(self.finished)
        self.proc.errorOccurred.connect(self.process_error)
        self.build_ui()
        self.apply_theme()
        self.controls()
        if self.flatpak:
            QTimer.singleShot(0, self.reload)
        else:
            self.status.setText('A Flatpak nincs telepítve.')

    def build_ui(self):
        root = QWidget()
        root.setObjectName('root')
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        middle = QHBoxLayout()
        middle.setSpacing(0)
        outer.addLayout(middle, 1)
        rail = QFrame()
        rail.setObjectName('rail')
        rail.setFixedWidth(205)
        middle.addWidget(rail)
        nav = QVBoxLayout(rail)
        nav.setContentsMargins(12, 20, 12, 16)
        nav.setSpacing(6)
        brand = QHBoxLayout()
        mark = QLabel()
        mark.setPixmap(icon('cube', '#20d4df', 38).pixmap(38, 38))
        brand.addWidget(mark)
        words = QVBoxLayout()
        words.setSpacing(0)
        words.addWidget(label('FlatClick', 'brand'))
        words.addWidget(label('Flatpak-kezelő', 'muted'))
        brand.addLayout(words)
        nav.addLayout(brand)
        nav.addSpacing(28)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = {}
        for key, title, glyph in (
            ('overview','Áttekintés','home'), ('browse','Böngészés','search'),
            ('install','Telepítés URL-ből','download'), ('apps','Telepített appok','layers'),
            ('updates','Frissítések','refresh'), ('settings','Beállítások','settings'),
            ('about','Névjegy','info')):
            b = button(title, glyph, 'nav')
            nav.addWidget(b)
            self.nav_buttons[key] = b
            b.clicked.connect(lambda checked=False, k=key: self.navigate(k))
            if key not in ('browse', 'install', 'settings', 'about'):
                b.setCheckable(True)
                self.nav_group.addButton(b)
            if key == 'updates':
                nav.addSpacing(10)
        self.nav_buttons['overview'].setChecked(True)
        nav.addStretch()
        nav.addWidget(label('FlatClick  ·  0.3.0', 'muted'))
        content = QWidget()
        content.setObjectName('content')
        middle.addWidget(content, 1)
        main = QVBoxLayout(content)
        main.setContentsMargins(24, 22, 24, 16)
        main.setSpacing(14)
        top = QHBoxLayout()
        headings = QVBoxLayout()
        headings.setSpacing(3)
        self.heading = label('Üdvözöl a FlatClick!', 'heading')
        self.subtitle = label('Flatpak-alkalmazások telepítése, kezelése és frissítése egyszerűen.', 'muted')
        self.subtitle.setWordWrap(True)
        headings.addWidget(self.heading)
        headings.addWidget(self.subtitle)
        top.addLayout(headings, 1)
        self.check = button('Frissítések keresése', 'refresh')
        self.check.clicked.connect(self.check_updates)
        top.addWidget(self.check)
        main.addLayout(top)
        self.install_card = QFrame()
        self.install_card.setObjectName('card')
        box = QVBoxLayout(self.install_card)
        box.setContentsMargins(16, 15, 16, 15)
        box.setSpacing(12)
        cap = QHBoxLayout()
        down = QLabel()
        down.setPixmap(icon('download', '#20d4df', 30).pixmap(30, 30))
        cap.addWidget(down)
        words = QVBoxLayout()
        words.setSpacing(2)
        words.addWidget(label('Alkalmazás telepítése URL-ből', 'section'))
        words.addWidget(label('Másold ki az alkalmazás címét a Flathub oldaláról.', 'muted'))
        cap.addLayout(words, 1)
        box.addLayout(cap)
        line = QHBoxLayout()
        self.url = QLineEdit()
        self.url.setPlaceholderText('https://flathub.org/apps/org.gimp.GIMP')
        line.addWidget(self.url, 1)
        self.paste = button('Beillesztés', 'paste')
        self.paste.clicked.connect(lambda: self.url.setText(QApplication.clipboard().text().strip()))
        line.addWidget(self.paste)
        self.install = button('Telepítés', 'download', 'primary')
        self.install.clicked.connect(self.install_url)
        line.addWidget(self.install)
        box.addLayout(line)
        main.addWidget(self.install_card)
        section = QHBoxLayout()
        self.section = label('Telepített alkalmazások', 'section')
        section.addWidget(self.section, 1)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Keresés…')
        self.search.setMaximumWidth(185)
        self.search.hide()
        section.addWidget(self.search)
        self.refresh = button('Lista frissítése', 'refresh')
        self.refresh.clicked.connect(self.reload)
        section.addWidget(self.refresh)
        main.addLayout(section)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(1)
        self.tree.setHeaderHidden(True)
        self.tree.setRootIsDecorated(False)
        self.tree.setIndentation(0)
        self.tree.setUniformRowHeights(False)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main.addWidget(self.tree, 1)
        actions = QHBoxLayout()
        self.update = button('Kijelölt frissítése', 'refresh')
        self.update.clicked.connect(self.update_selected)
        self.remove = button('Eltávolítás')
        self.remove.clicked.connect(self.uninstall)
        self.update_all = button('Összes frissítése', 'refresh', 'primary')
        self.update_all.clicked.connect(self.update_everything)
        actions.addWidget(self.update)
        actions.addWidget(self.remove)
        actions.addStretch()
        actions.addWidget(self.update_all)
        main.addLayout(actions)
        self.log_button = button('Napló megjelenítése')
        self.log_button.setCheckable(True)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(3000)
        self.log.setMaximumHeight(140)
        self.log.hide()
        self.log_button.toggled.connect(self.toggle_log)
        main.addWidget(self.log_button, 0, Qt.AlignmentFlag.AlignLeft)
        main.addWidget(self.log)
        footer = QFrame()
        footer.setObjectName('footer')
        foot = QHBoxLayout(footer)
        foot.setContentsMargins(14, 7, 14, 7)
        self.status = label('Kész', 'muted')
        self.status.setWordWrap(True)
        foot.addWidget(self.status, 1)
        self.progress = QProgressBar()
        self.progress.setFixedWidth(100)
        self.progress.setTextVisible(False)
        self.progress.setValue(0)
        foot.addWidget(self.progress)
        foot.addWidget(label('FlatClick', 'muted'))
        outer.addWidget(footer)
        # Keep the existing local bundle operation accessible from the install field.
        self.local = button('Helyi .flatpak fájl…')
        self.local.clicked.connect(self.install_file)
        box.addWidget(self.local, 0, Qt.AlignmentFlag.AlignLeft)
        self.local.hide()
        self.url.textChanged.connect(self.controls)
        self.tree.itemSelectionChanged.connect(self.controls)
        self.tree.itemSelectionChanged.connect(self.highlight_rows)
        self.search.textChanged.connect(self.filter_rows)

    def highlight_rows(self):
        for n in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(n)
            card = self.tree.itemWidget(item, 0)
            if card:
                card.setProperty('active', item is self.tree.currentItem())
                card.style().unpolish(card)
                card.style().polish(card)

    def apply_theme(self):
        QApplication.instance().setStyleSheet(DARK + (LIGHT if self.light else ''))

    def navigate(self, key):
        if key == 'browse':
            QDesktopServices.openUrl(QUrl('https://flathub.org'))
            return
        if key == 'settings':
            dialog = QDialog(self)
            dialog.setWindowTitle('Beállítások')
            layout = QVBoxLayout(dialog)
            theme = QPushButton('Sötét téma' if self.light else 'Világos téma')
            def change():
                self.light = not self.light
                self.settings.setValue('theme', 'light' if self.light else 'dark')
                self.apply_theme()
                theme.setText('Sötét téma' if self.light else 'Világos téma')
            theme.clicked.connect(change)
            layout.addWidget(theme)
            local = QPushButton('Helyi .flatpak fájl telepítése…')
            local.clicked.connect(lambda: (dialog.accept(), self.install_file()))
            layout.addWidget(local)
            close = QPushButton('Bezárás')
            close.clicked.connect(dialog.accept)
            layout.addWidget(close)
            dialog.exec()
            return
        if key == 'about':
            QMessageBox.about(self, 'Névjegy', 'FlatClick 0.3.0\n\nGrafikus Flatpak-kezelő\nKészítette Vaizer Ákos')
            return
        if key == 'install':
            key = 'overview'
        self.page = key
        self.nav_buttons[key].setChecked(True)
        self.install_card.setVisible(key == 'overview')
        self.local.setVisible(key == 'overview' and self.local.isVisible())
        self.search.setVisible(key == 'apps')
        self.heading.setText({'overview':'Üdvözöl a FlatClick!', 'apps':'Telepített alkalmazások',
                              'updates':'Frissítések'}[key])
        self.subtitle.setText({'overview':'Flatpak-alkalmazások telepítése, kezelése és frissítése egyszerűen.',
                               'apps':'A gépen telepített Flatpak alkalmazások kezelése.',
                               'updates':'Az elérhető alkalmazásfrissítések áttekintése.'}[key])
        self.section.setText('Elérhető frissítések' if key == 'updates' else 'Telepített alkalmazások')
        self.filter_rows()
        if key == 'overview':
            self.url.setFocus()

    def app_icon(self, app_id):
        home = Path.home() / '.local/share/flatpak/exports/share/icons/hicolor'
        system = Path('/var/lib/flatpak/exports/share/icons/hicolor')
        for root in (home, system):
            for size in ('64x64', '48x48', '128x128', '32x32', 'scalable'):
                for ext in ('.png', '.svg'):
                    p = root / size / 'apps' / (app_id + ext)
                    if p.is_file():
                        return QIcon(str(p))
        themed = QIcon.fromTheme(app_id)
        return themed if not themed.isNull() else icon('cube', '#20d4df', 38)

    def sort_key(self, row):
        recent = getattr(self, "_recent_installs", [])
        key = (row[1], row[3])

        priority = recent.index(key) if key in recent else len(recent)

        return priority, row[0].casefold()

    def mutated(self, results):
        installed = any(
            args and args[0] == "install" and code == 0
            for args, code, out, err in results
        )

        if installed:
            self._before_install = {
                (row[1], row[3]) for row in self.rows
            }

        super().mutated(results)

    def ask_startup_updates(self):
        if not self.flatpak:
            return

        if self.busy:
            QTimer.singleShot(500, self.ask_startup_updates)
            return

        dialog = QMessageBox(self)
        dialog.setWindowTitle("FlatClick")
        dialog.setIcon(QMessageBox.Icon.Question)
        dialog.setText("Keressek frissítéseket?")
        dialog.setInformativeText(
            "A FlatClick ellenőrzi a telepített alkalmazások frissítéseit."
        )

        yes = dialog.addButton("Igen", QMessageBox.ButtonRole.YesRole)
        later = dialog.addButton("Később", QMessageBox.ButtonRole.RejectRole)
        dialog.setDefaultButton(yes)
        dialog.setEscapeButton(later)

        dialog.exec()

        if dialog.clickedButton() == yes:
            self.check_updates()

    def loaded(self, results):
        if (
            not getattr(self, "_startup_prompt_scheduled", False)
            and results[0][1] == 0
        ):
            self._startup_prompt_scheduled = True
            QTimer.singleShot(400, self.ask_startup_updates)

        before = getattr(self, "_before_install", None)
        new_keys = []

        if before is not None and results[0][1] == 0:
            from flatpak_core import parse_list

            updated_rows = parse_list(results[0][2])

            new_keys = [
                (row[1], row[3])
                for row in updated_rows
                if (row[1], row[3]) not in before
            ]

            recent = getattr(self, "_recent_installs", [])
            self._recent_installs = new_keys + [
                key for key in recent if key not in new_keys
            ]

        self._before_install = None

        super().loaded(results)

        if new_keys:
            self.tree.scrollToTop()
            self.tree.clearSelection()

            if self.tree.topLevelItemCount():
                self.tree.setCurrentItem(
                    self.tree.topLevelItem(0)
                )

            self.status.setText(
                "A telepítés sikerült. Az új alkalmazás a lista tetején van."
            )

    def update_from_label(self, row):
        if self.busy or (row[1], row[3]) not in self.updates:
            return

        from flatpak_core import scope_option

        self.mutate(
            ["update", scope_option(row[3]), "--assumeyes", row[1]],
            row[0] + " frissítése…"
        )

    def render(self):
        previous = self.selected()
        self.tree.clear()
        for row in sorted(self.rows, key=self.sort_key):
            name, ref, version, scope = row
            app_id = ref.split('/')[1]
            item = QTreeWidgetItem()
            item.setData(0, Qt.ItemDataRole.UserRole, row)
            item.setSizeHint(0, QSize(0, 78))
            self.tree.addTopLevelItem(item)
            card = QFrame()
            card.setObjectName('appRow')
            card.mousePressEvent = lambda event, i=item: self.tree.setCurrentItem(i)
            card.mouseDoubleClickEvent = lambda event, r=row: (
                self.launch_row(r)
                if event.button() == Qt.MouseButton.LeftButton else None
            )

            layout = QHBoxLayout(card)
            layout.setContentsMargins(14, 8, 12, 8)
            layout.setSpacing(12)
            art = QLabel()
            art.setPixmap(self.app_icon(app_id).pixmap(38, 38))
            layout.addWidget(art)
            words = QVBoxLayout()
            words.setSpacing(1)
            recent = getattr(self, "_recent_installs", [])
            is_new = (ref, scope) in recent
            words.addWidget(
                label(name + ("  ·  ÚJ" if is_new else ""), 'appName')
            )
            words.addWidget(label(app_id, 'muted'))
            layout.addLayout(words, 1)
            layout.addWidget(label('Verzió: ' + (version or '—'), 'muted'))
            state = 'Frissítés elérhető' if (ref, scope) in self.updates else ('Naprakész' if self.checked else 'Nincs ellenőrizve')
            if (ref, scope) in self.updates:
                update_link = QPushButton("Frissítés elérhető")
                update_link.setCursor(Qt.CursorShape.PointingHandCursor)
                update_link.setToolTip("Kattints az alkalmazás frissítéséhez")
                update_link.setStyleSheet(
                    "QPushButton {background:transparent; border:0;"
                    "color:#20d4df; padding:6px; font-weight:600;}"
                    "QPushButton:hover {background:#075761; border-radius:6px;}"
                )
                update_link.clicked.connect(
                    lambda checked=False, r=row: self.update_from_label(r)
                )
                layout.addWidget(update_link)
            else:
                layout.addWidget(label(state, "good" if self.checked else "accent"))
            menu_button = button('', 'dots', 'tool')
            menu_button.setToolTip('Alkalmazás műveletei')
            menu_button.clicked.connect(lambda checked=False, r=row, i=item, b=menu_button: self.row_menu(r, i, b))
            trash = QPushButton()
            trash.setObjectName("tool")
            trash.setIcon(icon("trash", "#a0b5c5", 20))
            trash.setToolTip("Alkalmazás eltávolítása")
            trash.setCursor(Qt.CursorShape.PointingHandCursor)
            trash.setStyleSheet(
                "QPushButton {background:transparent;"
                "border:1px solid #395364; border-radius:7px;"
                "padding:6px;}"
                "QPushButton:hover {background:#66323b;"
                "border-color:#e66772;}"
            )
            trash.clicked.connect(
                lambda checked=False, r=row: self.delete_row(r)
            )
            layout.addWidget(trash)
            layout.addWidget(menu_button)
            for child in card.findChildren(QLabel):
                child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.tree.setItemWidget(item, 0, card)
            if previous and (ref, scope) == (previous[1], previous[3]):
                self.tree.setCurrentItem(item)
        self.filter_rows()
        self.controls()

    def filter_rows(self, *args):
        query = self.search.text().strip().casefold() if self.page == 'apps' else ''
        for n in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(n)
            row = item.data(0, Qt.ItemDataRole.UserRole)
            hidden = bool(query and query not in (row[0] + ' ' + row[1]).casefold())
            if self.page == 'updates':
                hidden = (row[1], row[3]) not in self.updates
            item.setHidden(hidden)
        self.controls()

    def row_menu(self, row, item, anchor):
        self.tree.setCurrentItem(item)
        menu = QMenu(self)
        launch = menu.addAction('Indítás')
        update = menu.addAction('Frissítés')
        update.setEnabled((row[1], row[3]) in self.updates)
        remove = menu.addAction('Eltávolítás')
        chosen = menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        if chosen == update:
            self.update_selected()
        elif chosen == remove:
            self.uninstall()
        elif chosen == launch:
            self.launch_row(row)

    def launch_row(self, row):
        if self.busy or not self.flatpak:
            return

        from flatpak_core import scope_option

        launcher = QProcess(self)
        launcher.setProgram(self.flatpak)
        launcher.setArguments(["run", scope_option(row[3]), row[1]])
        launcher.setProcessEnvironment(self.proc.processEnvironment())

        ok, _ = launcher.startDetached()
        launcher.deleteLater()

        if not ok:
            QMessageBox.warning(
                self, "Indítás", "Az alkalmazás indítása nem sikerült."
            )

    def queue(self, jobs, done=None):
        jobs = list(jobs)

        if self.busy or not self.flatpak:
            return

        if jobs:
            operation = jobs[0][0][0]

            titles = {
                "remote-add": "Telepítés folyamatban",
                "install": "Telepítés folyamatban",
                "update": "Frissítés folyamatban",
                "uninstall": "Eltávolítás folyamatban",
            }

            if operation in titles:
                existing = getattr(self, "operation_dialog", None)

                if existing is None:
                    self.operation_dialog = OperationDialog(
                        self,
                        titles[operation],
                        "A Flatpak művelet végrehajtása…"
                    )
                    self.operation_dialog.show()

        super().queue(jobs, done)

    def close_operation_dialog(self):
        if self.busy:
            return

        dialog = getattr(self, "operation_dialog", None)

        if dialog is not None:
            dialog.hide()
            dialog.deleteLater()
            self.operation_dialog = None

    def set_busy(self, busy):
        super().set_busy(busy)
        if not busy:
            QTimer.singleShot(0, self.close_operation_dialog)
        self.local.setEnabled(not busy and bool(self.flatpak))


from PySide6.QtWidgets import QComboBox

class EnhancedFlatClick(FlatClick):

    def build_ui(self):
        super().build_ui()

        layout = self.tree.parentWidget().layout()
        position = layout.indexOf(self.tree)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.quick_search = QLineEdit()
        self.quick_search.setPlaceholderText("Alkalmazás keresése…")
        self.quick_search.setClearButtonEnabled(True)
        toolbar.addWidget(self.quick_search, 1)

        self.filter_box = QComboBox()
        self.filter_box.addItems([
            "Mind",
            "Frissíthető",
            "Naprakész"
        ])
        self.filter_box.setStyleSheet(
            "QComboBox {background:#223542; color:#e7f1f7;"
            "border:1px solid #395364; border-radius:8px;"
            "padding:8px 14px;}"
            "QComboBox QAbstractItemView {background:#1b2b37;"
            "color:#e7f1f7; selection-background-color:#075761;}"
        )
        toolbar.addWidget(self.filter_box)

        layout.insertLayout(position, toolbar)

        self.quick_search.textChanged.connect(self.filter_rows)
        self.filter_box.currentIndexChanged.connect(self.filter_rows)

        self.check_time = QLabel("Még nem történt frissítésellenőrzés")
        self.check_time.setObjectName("muted")
        layout.insertWidget(position + 1, self.check_time)

        self.toast = QLabel(self)
        self.toast.setTextFormat(Qt.TextFormat.PlainText)
        self.toast.setWordWrap(True)
        self.toast.setMaximumWidth(360)
        self.toast.setStyleSheet(
            "QLabel {background:#075761; color:#e0ffff;"
            "border:1px solid #20d4df; border-radius:10px;"
            "padding:12px 18px; font-size:14px; font-weight:600;}"
        )
        self.toast.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        self.toast.hide()

        self.toast_timer = QTimer(self)
        self.toast_timer.setSingleShot(True)
        self.toast_timer.timeout.connect(self.toast.hide)

    def notify_success(self, message):
        self.toast.setText("✓  " + message)
        self.toast.adjustSize()

        self.toast.move(
            max(12, self.width() - self.toast.width() - 20),
            max(12, self.height() - self.toast.height() - 40)
        )

        self.toast.show()
        self.toast.raise_()
        self.toast_timer.start(4000)

    def filter_rows(self, *args):
        super().filter_rows(*args)

        if not hasattr(self, "quick_search"):
            return

        query = self.quick_search.text().strip().casefold()
        mode = self.filter_box.currentIndex()

        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            row = item.data(0, Qt.ItemDataRole.UserRole)

            if not row:
                continue

            matches = not query or query in (
                row[0] + " " + row[1]
            ).casefold()

            available = (row[1], row[3]) in self.updates

            if mode == 1:
                matches = matches and available
            elif mode == 2:
                matches = matches and self.checked and not available

            if not item.isHidden():
                item.setHidden(not matches)
            elif not matches:
                item.setHidden(True)

    def refresh_counter(self):
        count = len(self.updates)

        if self.checked:
            self.nav_buttons["updates"].setText(
                f"Frissítések ({count})"
            )
        else:
            self.nav_buttons["updates"].setText("Frissítések")

    def render(self):
        super().render()
        self.refresh_counter()

    def updates_found(self, scopes, results):
        super().updates_found(scopes, results)

        if self.checked:
            from datetime import datetime
            self.last_check_text = datetime.now().strftime(
                "Utolsó ellenőrzés · %Y.%m.%d. %H:%M"
            )
            self.check_time.setText(self.last_check_text)

        self.refresh_counter()

    def mutated(self, results):
        successful = all(code == 0 for _, code, _, _ in results)

        self.saved_check = None

        if successful and self.checked:
            if all(args[0] == "uninstall" for args, _, _, _ in results):
                self.saved_check = self.updates.copy()

        if successful:
            operations = {args[0] for args, _, _, _ in results}

            if "install" in operations:
                self.notify_success("Sikeres telepítés")
            elif "update" in operations:
                self.notify_success("Sikeres frissítés")
            elif "uninstall" in operations:
                self.notify_success("Sikeres eltávolítás")

        super().mutated(results)

    def loaded(self, results):
        saved = getattr(self, "saved_check", None)
        self.saved_check = None

        super().loaded(results)

        if saved is not None and results[0][1] == 0:
            installed = {(row[1], row[3]) for row in self.rows}
            self.updates = saved & installed
            self.checked = True
            self.render()

        self.refresh_counter()




PATHS["trash"] = (
    '<path d="M3 6h18 M9 6V3h6v3 '
    'M6 6l1 15h10l1-15 M10 10v7 M14 10v7"/>'
)


class CompactFlatClick(EnhancedFlatClick):

    def build_ui(self):
        super().build_ui()

        main_layout = self.tree.parentWidget().layout()

        footer = self.status.parentWidget()
        if footer and footer.objectName() == "footer":
            footer.hide()

        for index in reversed(range(main_layout.count())):
            item = main_layout.itemAt(index)
            row_layout = item.layout()

            if row_layout is None:
                continue

            contains_update = any(
                row_layout.itemAt(i).widget() is self.update
                for i in range(row_layout.count())
            )

            if contains_update:
                row_layout.removeWidget(self.update)
                row_layout.removeWidget(self.remove)
                row_layout.removeWidget(self.update_all)

                self.update.hide()
                self.remove.hide()

                main_layout.takeAt(index)
                row_layout.deleteLater()
                break

        position = main_layout.indexOf(self.tree)

        main_layout.insertWidget(
            position,
            self.update_all,
            0,
            Qt.AlignmentFlag.AlignRight
        )

        self.update_all.setVisible(self.page == "updates")

        if hasattr(self, "check_time"):
            self.check_time.hide()

        self.tree.setMinimumHeight(180)

    def navigate(self, key):
        super().navigate(key)
        self.update_all.setVisible(self.page == "updates")

    def delete_row(self, row):
        if self.busy or not self.flatpak:
            return

        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            current = item.data(0, Qt.ItemDataRole.UserRole)

            if current and current[1:4] == row[1:4]:
                self.tree.setCurrentItem(item)
                self.uninstall()
                return


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('FlatClick')
    window = CompactFlatClick()
    window.show()
    return app.exec()

if __name__ == '__main__':
    sys.exit(main())
