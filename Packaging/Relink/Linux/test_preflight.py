"""Negative controls. No modification of the host toolchain or its headers."""
from pathlib import Path
import copy
import os
import runpy
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE / 'preflight.py'), run_name='_preflight')
PIN = API['PIN']
PROFILE = HERE / 'Toolchain07.json'


class Tests(unittest.TestCase):
    def test_pins(self):
        for file, pin in [(PROFILE, '0' * 64), (HERE / 'preflight.py', PIN)]:
            with self.assertRaises(RuntimeError):
                API['read_profile'](file, pin)

    def test_changed_tool_and_header(self):
        original = API['read_profile'](PROFILE, PIN)
        changed = copy.deepcopy(original)
        changed['tools']['tools']['ld'] = '0' * 64
        changed['headers']['include/glog/logging.h'] = '0' * 64
        with patch.dict(API['preflight'].__globals__, abi=lambda: original['tools']):
            result = API['preflight'](changed, None)
        self.assertEqual(result['status'], 'refused')
        self.assertEqual(result['toolDifferences'], ['tools.ld'])
        self.assertEqual(result['headers']['changed'], ['include/glog/logging.h'])
        self.assertEqual(result['headers']['count'], 368)
        self.assertIsNone(result['probe'])

    def test_foreign_search_path(self):
        data = API['read_profile'](PROFILE, PIN)
        with patch.dict(os.environ, CPATH='.'), patch('subprocess.Popen', side_effect=AssertionError('compiler called')):
            result = API['preflight'](data, None)
        self.assertEqual(result['status'], 'refused')
        self.assertTrue(any('env -i' in text for text in result['issues']))


if __name__ == '__main__':
    unittest.main()
