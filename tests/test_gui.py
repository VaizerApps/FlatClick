"""Offscreen integration tests with a simulated Flatpak CLI. Requires PySide6."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication, QMessageBox
from flatclick import FlatClick

FAKE = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ['FAKE_FLATPAK_LOG'], 'a') as f:
    f.write(json.dumps(args) + '\\n')
if args[0] == 'list':
    print('GIMP\\torg.gimp.GIMP/x86_64/stable\\t3.0\\tuser')
elif args[0] == 'remote-ls':
    print('org.gimp.GIMP/x86_64/stable')
"""


class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        fake = self.root / 'flatpak'
        fake.write_text(FAKE)
        fake.chmod(0o755)
        self.log = self.root / 'commands'
        self.env = patch.dict(os.environ, {'PATH': str(self.root) + os.pathsep + os.environ['PATH'],
                                           'FAKE_FLATPAK_LOG': str(self.log)})
        self.env.start()
        self.dialog = patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes)
        self.dialog.start()
        self.window = FlatClick()
        self.window.show()
        self.wait_idle()

    def wait_idle(self):
        deadline = time.monotonic() + 8
        for _ in range(3):
            self.app.processEvents()
            time.sleep(.02)
        while self.window.busy and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(.01)
        self.assertFalse(self.window.busy, 'Flatpak process timed out')

    def commands(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def tearDown(self):
        self.window.close()
        self.dialog.stop()
        self.env.stop()
        self.temp.cleanup()

    def test_navigation(self):
        self.window.navigate('apps')
        self.assertTrue(self.window.search.isVisible())
        self.window.search.setText('missing')
        self.assertTrue(self.window.tree.topLevelItem(0).isHidden())
        self.window.search.clear()
        self.window.navigate('updates')
        self.window.check_updates()
        self.wait_idle()
        self.assertFalse(self.window.tree.topLevelItem(0).isHidden())
        self.window.navigate('overview')
        self.assertTrue(self.window.install_card.isVisible())

    def test_management(self):
        self.assertEqual(self.window.tree.topLevelItemCount(), 1)
        self.window.tree.setCurrentItem(self.window.tree.topLevelItem(0))
        self.window.check_updates()
        self.wait_idle()
        self.assertTrue(self.window.update_all.isEnabled())
        self.window.update_selected()
        self.wait_idle()
        self.assertIn(['update', '--user', '--assumeyes', 'app/org.gimp.GIMP/x86_64/stable'], self.commands())
        self.window.check_updates()
        self.wait_idle()
        self.window.update_everything()
        self.wait_idle()
        self.assertIn(['update', '--user', '--assumeyes'], self.commands())
        self.window.tree.setCurrentItem(self.window.tree.topLevelItem(0))
        self.window.uninstall()
        self.wait_idle()
        self.assertIn(['uninstall', '--user', '--assumeyes', 'app/org.gimp.GIMP/x86_64/stable'], self.commands())

    def test_link_install(self):
        self.window.url.setText('https://flathub.org/apps/org.mozilla.firefox')
        self.assertTrue(self.window.install.isEnabled())
        self.window.install_url()
        self.wait_idle()
        self.assertIn(['install', '--user', '--app', '--assumeyes', 'flathub', 'org.mozilla.firefox'], self.commands())


if __name__ == '__main__':
    unittest.main()
