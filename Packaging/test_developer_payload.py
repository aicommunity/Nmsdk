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

    def test_separate_native_kits_per_build(self):
        for build in dev.REVIEWED_BUILDS:
            driver = dev.linux_driver('a' * 64, build)
            self.assertIn(build.version.encode(), driver)
            self.assertIn(build.version.encode(), dev.instructions('toolchain', build))
        for key in ('linux_kit', 'linux_index', 'windows_kit', 'windows_index', 'inventory'):
            self.assertEqual(len({getattr(build, key) for build in dev.REVIEWED_BUILDS}), len(dev.REVIEWED_BUILDS))

    def test_windows_kit_uses_only_selected_inputs(self):
        driver = b'set(pin "${RECIPE_SHA256}")'
        marker = '/INCLUDE:nmsdk_distribution_identity'
        targets = {n: dict(inputs=['@factory'], link=[] if n == dev.PROBE else [marker])
                   for n in ('NeuroModeler', 'NeuroModelerConsole', dev.PROBE)}
        original = dict(schema=1, release=dev.VERSION, snapshot=dev.SNAPSHOT,
                        msvc='14.44.35207', sdk='10.0.26100.0', targets=targets,
                        tools=['x'] * 4, system=['x'] * 13, implicit=['x'] * 5,
                        dependencies={'Platform21.cmake': dev.digest(driver),
                                      'runtime/THIRD-PARTY-NOTICES.txt': 'c' * 64})
        recipe, pins, script = dev.windows_recipe(original, driver, 'b' * 64)
        self.assertIn(dev.digest(recipe).encode(), script)
        self.assertNotIn('Platform21.cmake', pins)
        self.assertNotIn(b'RECIPE_SHA256', script)
        self.assertNotIn(b'recipe.json', recipe)
        self.assertEqual(pins['recipe.json'], dev.digest(recipe))
        with self.assertRaisesRegex(ValueError, 'Wrong Windows SDK driver'):
            dev.windows_recipe(original, driver + b' ', 'b' * 64)
        with self.assertRaisesRegex(ValueError, 'Unexpected MSVC kit'):
            dev.windows_recipe(dict(original, msvc='14.52.37025'), driver, 'b' * 64)
        targets['NeuroModeler']['link'] = []
        with self.assertRaisesRegex(ValueError, 'Unexpected Windows link'):
            dev.windows_recipe(original, driver, 'b' * 64)

    def test_probe_does_not_link_product_identity(self):
        env = dict(tools={}, system={}, implicit={}, msvc='14.44.35207', sdk='10.0.26100.0',
                   targets={'NeuroModelerConsole': dict(flags=['/std:c++20'],
                                                        link=['/INCLUDE:nmsdk_distribution_identity'])})
        driver = b'function(_nm21_tools)\nfunction(_nm21_run tool lines)\nfunction(_nm21_headers)\n'
        probe = dev.windows_probe(dev.document(env), driver)
        self.assertIn(b'Visual Studio/2022/', probe)
        self.assertIn(b'14.44.35207', probe)
        self.assertIn(b'\\"implicit\\":5', probe)
        self.assertIn(b'check_developer()', probe)
        self.assertNotIn(b'_nm09_', probe)
        self.assertNotIn(b'nmsdk_distribution_identity', probe)
        with self.assertRaisesRegex(ValueError, 'Wrong preflight driver'):
            dev.windows_probe(dev.document(env), b'')

    def test_only_current_platform_in_exercise(self):
        text = dev.instructions('GCC').decode('utf-8')
        self.assertIn(dev.VERSION, text)
        self.assertIn('GCC', text)
        self.assertNotIn('0.0.0.7', text)
        self.assertNotIn('0.0.0.9', text)
