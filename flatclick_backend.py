#!/usr/bin/python3
"""Graphical Flatpak manager for blackPantherOS and other Qt6 desktops."""
from pathlib import Path

from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QTimer
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QFileDialog, QMainWindow, QMessageBox
from flatpak_core import flathub_id, normalize_ref, parse_list, scope_option, valid_ref

BASE = Path(__file__).resolve().parent
REPO = 'https://dl.flathub.org/repo/flathub.flatpakrepo'


class Manager(QMainWindow):
    def toggle_log(self, show):
        self.log.setVisible(show)
        self.log_button.setText('Napló elrejtése' if show else 'Napló megjelenítése')

    def selected(self):
        item = self.tree.currentItem()
        return item.data(0, Qt.ItemDataRole.UserRole) if item else None

    def controls(self, *args):
        ready = bool(self.flatpak) and not self.busy
        selected = self.selected() if hasattr(self, 'tree') else None
        for widget in (self.url, self.paste, self.local, self.refresh, self.check, self.tree):
            widget.setEnabled(ready)
        self.install.setEnabled(ready and bool(flathub_id(self.url.text())))
        self.remove.setEnabled(ready and bool(selected))
        self.update.setEnabled(ready and bool(selected) and (selected[1], selected[3]) in self.updates)
        self.update_all.setEnabled(ready and bool(self.updates))

    def set_busy(self, busy):
        self.busy = busy
        self.progress.setRange(0, 0 if busy else 100)
        if not busy:
            self.progress.setValue(0)
        self.controls()

    def queue(self, jobs, done=None):
        if self.busy or not self.flatpak:
            return
        self.jobs = list(jobs)
        self.done = done
        self.results = []
        self.set_busy(True)
        self.next_job()

    def next_job(self):
        if not self.jobs:
            self.current = None
            self.set_busy(False)
            if self.done:
                self.done(self.results)
            return
        args, label = self.jobs.pop(0)
        self.current = (args, label)
        self.stdout = ''
        self.stderr = ''
        self.failed_start = False
        self.status.setText(label)
        self.log.appendPlainText('$ flatpak ' + ' '.join(args))
        self.proc.start(self.flatpak, args)

    def read_stdout(self):
        data = bytes(self.proc.readAllStandardOutput()).decode('utf-8', 'replace')
        self.stdout += data
        self.append_log(data)

    def read_stderr(self):
        data = bytes(self.proc.readAllStandardError()).decode('utf-8', 'replace')
        self.stderr += data
        self.append_log(data)

    def append_log(self, data):
        if data:
            self.log.moveCursor(QTextCursor.MoveOperation.End)
            self.log.insertPlainText(data.replace('\r', '\n'))
            self.log.moveCursor(QTextCursor.MoveOperation.End)

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart and self.current:
            self.failed_start = True
            self.stderr += self.proc.errorString()
            self.finish_job(-1)

    def finished(self, code, status):
        if not self.current:
            return
        self.read_stdout()
        self.read_stderr()
        self.finish_job(code if status == QProcess.ExitStatus.NormalExit else -1)

    def finish_job(self, code):
        if not self.current:
            return
        self.results.append((self.current[0], code, self.stdout, self.stderr))
        self.current = None
        QTimer.singleShot(0, self.next_job)

    def reload(self):
        self.queue([(['list', '--app', '--columns=name:f,ref:f,version:f,installation:f'],
                     'Telepített alkalmazások betöltése…')], self.loaded)

    def loaded(self, results):
        _, code, out, err = results[0]
        if code:
            self.error('A lista betöltése nem sikerült.', err)
            return
        self.rows = parse_list(out)
        self.updates.clear()
        self.checked = False
        self.render()
        self.status.setText(f'{len(self.rows)} telepített alkalmazás.')

    def check_updates(self):
        if not self.rows:
            self.status.setText('Nincs telepített alkalmazás.')
            return
        scopes = sorted({row[3] for row in self.rows})
        jobs = [(['remote-ls', scope_option(s), '--updates', '--app', '--columns=ref:f'],
                 f'Frissítések keresése ({s})…') for s in scopes]
        self.queue(jobs, lambda results: self.updates_found(scopes, results))

    def updates_found(self, scopes, results):
        if any(code for _, code, _, _ in results):
            self.checked = False
            self.updates.clear()
            self.render()
            self.error('A frissítések ellenőrzése nem sikerült.',
                       '\n'.join(err for _, code, _, err in results if code))
            return
        available = set()
        for scope, (_, _, out, _) in zip(scopes, results):
            available.update((normalize_ref(line.strip()), scope) for line in out.splitlines() if valid_ref(line.strip()))
        installed = {(r[1], r[3]) for r in self.rows}
        self.updates = available & installed
        self.checked = True
        self.render()
        self.status.setText(f'{len(self.updates)} alkalmazáshoz érhető el frissítés.')

    def install_url(self):
        app_id = flathub_id(self.url.text())
        if not app_id or self.busy:
            return
        if any(r[1].split('/')[1] == app_id for r in self.rows):
            QMessageBox.information(self, 'Már telepítve', 'Ez az alkalmazás már szerepel a listában.')
            return
        if QMessageBox.question(self, 'Telepítés', f'Telepíted ezt az alkalmazást?\n{app_id}\n\nA telepítés a felhasználói fiókba történik.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        jobs = [(['remote-add', '--user', '--if-not-exists', 'flathub', REPO], 'Flathub beállítása…')]
        # Chain the install only after remote-add succeeds.
        self.queue(jobs, lambda results: self.remote_ready(app_id, results))

    def remote_ready(self, app_id, results):
        if results[0][1]:
            self.error('A Flathub beállítása nem sikerült.', results[0][3])
            return
        self.mutate(['install', '--user', '--app', '--assumeyes', 'flathub', app_id], 'Telepítés…')

    def install_file(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Flatpak kiválasztása', str(Path.home()), 'Flatpak (*.flatpak)')
        if path:
            self.confirm_file(path)

    def confirm_file(self, path):
        if self.busy or not Path(path).is_file() or not path.lower().endswith('.flatpak'):
            return
        if QMessageBox.question(self, 'Helyi csomag', f'Telepíted ezt a csomagot?\n{path}',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.mutate(['install', '--user', '--bundle', '--assumeyes', str(Path(path).resolve())], 'Helyi csomag telepítése…')

    def update_selected(self):
        row = self.selected()
        if row and valid_ref(row[1]):
            self.mutate(['update', scope_option(row[3]), '--assumeyes', row[1]], 'Kijelölt alkalmazás frissítése…')

    def update_everything(self):
        if not self.updates:
            return
        scopes = sorted({r[3] for r in self.rows if (r[1], r[3]) in self.updates})
        jobs = [(['update', scope_option(s), '--assumeyes'], f'Alkalmazások és futtatókörnyezetek frissítése ({s})…') for s in scopes]
        self.queue(jobs, self.mutated)

    def uninstall(self):
        row = self.selected()
        if not row:
            return
        if QMessageBox.question(self, 'Eltávolítás', f'Eltávolítod ezt az alkalmazást?\n{row[0]}\n\nAz alkalmazás adatai megmaradnak.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.mutate(['uninstall', scope_option(row[3]), '--assumeyes', row[1]], 'Alkalmazás eltávolítása…')

    def mutate(self, args, label):
        self.queue([(args, label)], self.mutated)

    def mutated(self, results):
        failures = [(code, err) for _, code, _, err in results if code]
        if failures:
            self.error('A művelet nem sikerült. A részleteket a naplóban találod.', '\n'.join(e for _, e in failures))
        self.queue([(['list', '--app', '--columns=name:f,ref:f,version:f,installation:f'],
                     'Lista újratöltése…')], lambda r: self.after_mutation(r, bool(failures)))

    def after_mutation(self, results, failed):
        self.loaded(results)
        if not results[0][1]:
            self.status.setText('A művelet hibával zárult. Lásd a naplót.' if failed else 'A művelet sikerült. A lista frissült.')

    def error(self, message, detail):
        self.status.setText(message)
        self.toggle_log(True)
        self.log_button.setChecked(True)
        if detail:
            self.log.appendPlainText(detail)

    def closeEvent(self, event):
        if self.busy:
            self.status.setText('Várd meg a folyamat végét a bezáráshoz.')
            event.ignore()
        else:
            event.accept()

