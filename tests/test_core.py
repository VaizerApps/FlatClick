import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from flatpak_core import flathub_id, normalize_ref, parse_list, scope_option, valid_ref


class CoreTests(unittest.TestCase):
    def test_links(self):
        self.assertEqual(flathub_id('https://flathub.org/apps/org.gimp.GIMP?x=1'), 'org.gimp.GIMP')
        self.assertEqual(flathub_id(' https://www.flathub.org/apps/org.mozilla.firefox/ '), 'org.mozilla.firefox')
        for link in ('https://flathub.org.evil.test/apps/org.gimp.GIMP',
                     'https://flathub.org@evil.test/apps/org.gimp.GIMP',
                     'http://flathub.org/apps/org.gimp.GIMP',
                     'https://flathub.org/apps/--help',
                     'https://flathub.org/apps/org.gimp.GIMP%2Fetc',
                     'https://flathub.org:444/apps/org.gimp.GIMP', ''):
            self.assertIsNone(flathub_id(link), link)

    def test_refs(self):
        ref = 'org.gimp.GIMP/x86_64/stable'
        self.assertEqual(normalize_ref(ref), 'app/' + ref)
        self.assertTrue(valid_ref(ref))
        self.assertTrue(valid_ref('app/' + ref))
        self.assertFalse(valid_ref('runtime/org.gimp.GIMP/x86_64/stable'))
        self.assertFalse(valid_ref('--help'))

    def test_list(self):
        rows = parse_list('GIMP\torg.gimp.GIMP/x86_64/stable\t3.0\tuser\n'
                          'bad row\nFirefox\tapp/org.mozilla.firefox/x86_64/stable\t\tsystem\n')
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][1], 'app/org.gimp.GIMP/x86_64/stable')
        self.assertEqual(rows[1][3], 'system')

    def test_scopes(self):
        self.assertEqual(scope_option('user'), '--user')
        self.assertEqual(scope_option('system'), '--system')
        self.assertEqual(scope_option('extra'), '--installation=extra')
        with self.assertRaises(ValueError):
            scope_option('--help')


if __name__ == '__main__':
    unittest.main()
