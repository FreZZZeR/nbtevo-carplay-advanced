"""The NBTApps package (tools/nbtapps_pkg.py, nbtapps/): its file list is the installer's HUD-only list, its hooks call the
installer with arguments it takes, and, when a checkout of tom-pryor/nbtapps is named in NBTAPPS_HEADUNIT (its headunit/ folder),
nbtpkg.py accepts the archive."""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'tools'))
import nbtapps_pkg as pkg  # noqa: E402

SHELLS = [s for s in ('/bin/sh', shutil.which('ksh')) if s]


class Package(unittest.TestCase):
    def test_files_are_the_installers_hud_files(self):
        files = pkg.hud_files()
        self.assertIn('libCarPlayMenu-hud.so', files)
        self.assertIn('CarPlayMenu-hud.xml', files)
        self.assertNotIn('libCarPlayMenu.so', files)          # the full plugin is not in this package
        for name in files:
            self.assertTrue((HERE / 'plugin' / name).is_file(), name)
        dests = [f['dest'] for f in pkg.manifest('1.0.0')['install']['files']]
        self.assertEqual(sorted(dests), sorted(['${app}/carplay-advanced.sh'] + ['${app}/plugin/' + n for n in files]))

    def test_manifest_shape(self):
        m = pkg.manifest(pkg.installer_value('VERSION'))
        self.assertRegex(m['id'], r'^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+(-[a-z0-9]+)*)+$')
        self.assertFalse(m['id'].startswith('org.nbtapp.'))
        self.assertEqual(sorted(m['install']['hooks']), ['postInstall', 'preRemove'])
        for hook in m['install']['hooks'].values():
            self.assertTrue((HERE / 'nbtapps' / 'hooks' / Path(hook['script']).name).is_file())
        for log in m['logs']:
            self.assertRegex(log['path'], r'^/dev/shmem/[^/*?]+$')

    def test_listing(self):
        d = json.loads((HERE / 'nbtapps' / 'listing.json').read_text())
        self.assertLessEqual(len(d['summary']), 80)
        self.assertLessEqual(len(d['description']), 4000)
        self.assertRegex(d['category'], r'^[a-z][a-z0-9-]{0,31}$')

    def test_hooks_call_the_installer(self):
        installer = (HERE / 'carplay-advanced.sh').read_text()
        for hook, action in (('postInstall.sh', 'install'), ('preRemove.sh', 'uninstall')):
            path = HERE / 'nbtapps' / 'hooks' / hook
            for shell in SHELLS:
                self.assertEqual(subprocess.run([shell, '-n', str(path)]).returncode, 0, (shell, hook))
                with tempfile.TemporaryDirectory() as tmp:
                    # a stand-in installer in ${app} that says what it was asked
                    Path(tmp, 'carplay-advanced.sh').write_text('echo "$@"\n')
                    r = subprocess.run([shell, str(path)], env={'PATH': os.environ['PATH'], 'NBT_APP_DIR': tmp},
                                       capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                words = r.stdout.split()
                self.assertEqual(words[0], action)
                for flag in (w for w in words if w.startswith('--')):
                    self.assertRegex(installer, r'(?m)^\s*%s[ )|]' % re.escape(flag), flag)   # a case label of parse_args
            # no ${app}: the hook stops, it does not run the installer from the wrong place
            r = subprocess.run([SHELLS[0], str(path)], env={'PATH': os.environ['PATH']}, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)

    @unittest.skipUnless(os.environ.get('NBTAPPS_HEADUNIT'), 'NBTAPPS_HEADUNIT (headunit/ of tom-pryor/nbtapps) is not set')
    def test_nbtpkg_accepts_the_archive(self):
        head = os.environ['NBTAPPS_HEADUNIT']
        with tempfile.TemporaryDirectory() as tmp:
            out, src = pkg.OUT, pkg.SRC
            pkg.OUT, pkg.SRC = tmp, os.path.join(tmp, 'src')
            try:
                version = pkg.installer_value('VERSION')
                pkg.stage(version)
                tool = os.path.join(head, 'tools', 'nbtpkg.py')
                self.assertEqual(subprocess.run([sys.executable, '-I', tool, 'build', pkg.SRC, '-o', tmp]).returncode, 0)
                archive = pkg.archive(version)
                self.assertEqual(subprocess.run([sys.executable, '-I', tool, 'verify', archive, '--unsigned']).returncode, 0)
            finally:
                pkg.OUT, pkg.SRC = out, src


if __name__ == '__main__':
    unittest.main()
