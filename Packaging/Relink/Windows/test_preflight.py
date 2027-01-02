"""Small offline negative checks. Use only a new temporary tree in the caller's directory."""
import json
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE / 'preflight.py'), run_name='_preflight')
PIN = '624425ac6ad43c8c8ee028f0df6f18c9561d9233081bbee4cc6de6a7f67bb3c2'


class Tests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix='preflight-', dir=Path.cwd())
        self.addCleanup(area.cleanup)
        self.root = Path(area.name).resolve()
        self.args = SimpleNamespace(approved=PIN, vc=self.root/'vc', sdk=self.root/'sdk', out=None)

    def test_pins(self):
        files = ['kit.py', 'recipe.json', 'rebuild.py']
        for name in files:
            (self.root/name).write_bytes((HERE/name).read_bytes())
        check = API['checked_inputs']
        check(self.root, PIN)
        with self.assertRaises(ValueError):
            check(self.root, '0' * 64)
        for name in files:
            item = self.root/name
            original = item.read_bytes()
            item.write_bytes(original + b' ')
            with self.assertRaises(ValueError, msg=name):
                check(self.root, PIN)
            item.write_bytes(original)

    def test_missing_and_no_work(self):
        result = API['inspect'](self.args)
        self.assertEqual(result['status'], 'refused')
        self.assertEqual(result['matched'], {'tools': 0, 'system': 0})
        self.assertEqual(result['headerDirectories'], 0)
        self.assertFalse(list(self.root.iterdir()))

    def test_paths(self):
        for out in (self.root, self.root/'missing'/'report', self.args.vc/'report', self.args.sdk/'report'):
            self.args.out = out
            with self.assertRaises(ValueError):
                API['inspect'](self.args)
        self.args.vc = Path('relative')
        self.args.out = None
        with self.assertRaises(ValueError):
            API['inspect'](self.args)

    def test_changed_files_and_duplicate(self):
        # No tool or library is copied from the installed SDK.
        a = self.args
        recipe = json.loads((HERE/'recipe.json').read_bytes())
        for label in API['inspect'](a)['folders']:
            (self.root/label).mkdir(parents=True)
        for tool in recipe['tools']:
            parent = a.vc/'bin/Hostx64/x64' if tool in ('cl.exe', 'link.exe') else a.sdk/'bin'/recipe['sdk']/'x64'
            (parent/tool).write_bytes(b'Not a program')
        lib = a.sdk/'Lib'/recipe['sdk']/'um/x64'
        for f in recipe['system']:
            (lib/f).write_bytes(b'Not a library')
        (a.vc/'lib/x64/kernel32.lib').write_bytes(b'duplicate')
        a.out = self.root/'report'
        with patch('subprocess.run', side_effect=AssertionError('unexpected compilation')):
            result = API['inspect'](a)
        self.assertEqual(result['status'], 'refused')
        self.assertEqual(result['headerDirectories'], 6)
        self.assertEqual(result['matched'], {'tools': 0, 'system': 0})
        self.assertIsNotNone(result['tools']['cl.exe']['actual'])
        self.assertEqual(len(result['system']['kernel32.lib']['found']), 2)
        self.assertEqual(len(result['issues']), 17)
        self.assertEqual(list(a.out.iterdir()), [a.out/'report.json'])
        self.assertEqual(json.loads((a.out/'report.json').read_bytes()), result)

    def test_refused_or_skipped_probe(self):
        # Check the decision boundary without executing a compiler or changing real inputs.
        kit, driver, recipe = API['checked_inputs'](HERE, PIN)
        args = self.args
        report = {'issues': []}
        env = API['inspect'].__globals__
        with patch.dict(env, checked_inputs=lambda *_: (kit, driver, recipe),
                        inventory=lambda *_: report, probe=lambda *_: self.fail('unexpected compilation')):
            with patch.object(driver, 'toolchain', return_value=()) as call:
                self.assertEqual(API['inspect'](args)['status'], 'fingerprints-only')
                call.assert_called_once()
            args.out = self.root/'rejected'
            with patch.object(driver, 'toolchain', side_effect=ValueError('stale hash')):
                result = API['inspect'](args)
                self.assertFalse(result['toolchainVerified'])
                self.assertEqual(result['status'], 'refused')
                self.assertIsNone(result['probe'])


if __name__ == '__main__':
    unittest.main()
