"""Fast checks of the SDK hand-off. No installation or C++ compiler."""
import unittest

import developer_payload as dev


class TrialDeveloper(unittest.TestCase):
    def setUp(self):
        self.shared = {'/host/libQt.so': {'sha256': 'aa'}, '/host/libUnused.so': {'sha256': 'bb'}}
        self.libs = {'libQt.so.6': [2, 'aa'], 'libOther.so': [1, 'cc']}
        self.spec = dict(expected=dict(needed=['libQt.so.6', 'libc.so.6'], runpath=['$ORIGIN/lib']),
                         sequence=['@factory', 'Objects/0001.a', '/host/libQt.so', '-Wl,-rpath,$ORIGIN/lib',
                                   '/host/libUnused.so', 'Objects/0001.a', '-lpthread'])

    def test_keep_archive_positions_remove_host_paths(self):
        result = dev.linux_spec(self.spec, self.shared, self.libs)
        self.assertEqual(result['sequence'], ['object', 'object', 'lib/libQt.so.6', 'object', 'pthread'])
        self.assertEqual(result['objects'], ['@factory', 'Objects/0001.a', 'Objects/0001.a'])
        self.assertEqual(result['libraries'], ['libQt.so.6'])

    def test_reject_different_library_or_ambiguous_match(self):
        with self.assertRaisesRegex(ValueError, 'Incomplete link'):
            dev.linux_spec(self.spec, self.shared, {'libQt.so.6': [2, 'cc']})
        with self.assertRaisesRegex(ValueError, 'Missing required library'):
            dev.linux_spec(self.spec, self.shared, {})
        with self.assertRaisesRegex(ValueError, 'Ambiguous library'):
            dev.linux_spec(self.spec, self.shared, {**self.libs, 'alias': [2, 'aa']})

    def test_reject_duplicate_factory_path_or_unknown_flag(self):
        for token in ('@factory', '-lpthread', '/host/alien.o', '-Wl,other'):
            with self.subTest(token=token), self.assertRaises(ValueError):
                dev.linux_spec(dict(self.spec, sequence=self.spec['sequence'] + [token]), self.shared, self.libs)

    def test_fresh_script_seals_one_manifest(self):
        driver = dev.linux_driver('a' * 64)
        self.assertIn(b'--undefined=nmsdk_distribution_identity', driver)
        self.assertIn(b'0.0.0.21', driver)
        self.assertIn(b'a' * 64, driver)
        self.assertNotIn(b'0.0.0.7', driver)
        self.assertIn(b'-ffile-prefix-map=' + bytes([36]) + b'{KIT}/Include=src', driver)
        with self.assertRaises(ValueError):
            dev.linux_driver('missing')

    def test_only_current_platform_in_exercise(self):
        text = dev.instructions('GCC').decode('utf-8')
        self.assertIn(dev.VERSION, text)
        self.assertIn('GCC', text)
        self.assertNotIn('0.0.0.7', text)
        self.assertNotIn('0.0.0.9', text)
