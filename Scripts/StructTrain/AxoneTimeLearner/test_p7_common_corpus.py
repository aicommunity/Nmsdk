"""New portable namespace and compiler-core contracts; no codegen or model."""
import copy
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import p7_common_corpus as corpus
import native_test_extension as extension


def declared():
    own = dict(root_commit='a'*40, bin_commit='b'*40)
    selected = dict(frozen_cpp_scope_reused=True, bin_commit=own['bin_commit'])
    policy = dict(corpus_scopes=list(corpus.SCOPES), common_corpus=corpus.specification(own['bin_commit']),
                  full_bound_build_allowed=True, frozen_test_source={}, bound_p7_listing={})
    return own, policy, selected


class CommonP7Corpus(unittest.TestCase):
    def test_01_three_peers_share_short_data_bound_directory(self):
        value = corpus.specification('b'*40, '02')
        self.assertEqual(value['directory'], r'C:\Projects\axp7-bbbbbbbbbbbb-02')
        self.assertEqual(value['peers'], ['10.245.1.15', '10.245.1.14', '10.245.1.8'])
        self.assertFalse(value['compiler_execution_authorized'])
        self.assertFalse(value['scientific_P7_admitted'])
        with self.assertRaises(ValueError): corpus.specification('b'*40, '00')

    def test_02_wrong_directory_bin_peer_or_boolean_type_is_refused(self):
        for key, value in (('directory', r'E:\wrong'), ('bin_commit', 'e'*40), ('peers', corpus.PEERS[:-1]),
                           ('source_code_and_configs_only', 1), ('schema_version', True)):
            own, policy, selected = declared(); policy['common_corpus'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): corpus.plan(own, policy, selected, Path('output'))

    def test_03_full_bound_requires_common_scope_and_rejects_retained_or_wrong_bin_scopes(self):
        for mode in ('missing', 'retained', 'scopes', 'wrong-selected'):
            own, policy, selected = declared()
            if mode == 'missing': policy.pop('common_corpus')
            elif mode == 'retained': policy['retained_preparation'] = {}
            elif mode == 'scopes': policy['corpus_scopes'] = ['arbitrary']
            else: selected['bin_commit'] = 'e'*40
            with self.subTest(mode=mode), self.assertRaises(ValueError): corpus.plan(own, policy, selected, Path('output'))

    def test_04_legacy_default_does_not_change_location_or_authorize_new_namespace(self):
        own, policy, selected = declared(); output = Path('old-output')
        old = corpus.plan(own, {}, None, output)
        self.assertEqual(old['directory'], output/'source'); self.assertFalse(old['external_to_build_output'])
        with self.assertRaisesRegex(ValueError, 'legacy_build'): corpus.plan(own, policy, None, output)

    def test_05_existing_common_directory_refuses_without_mutation(self):
        own, policy, selected = declared(); location = corpus.plan(own, policy, selected, Path('output'))
        with patch.object(Path, 'exists', return_value=True), patch.object(Path, 'mkdir') as mkdir:
            with self.assertRaisesRegex(ValueError, 'fresh_common_directory'): corpus.preflight(location)
            mkdir.assert_not_called()

    def test_06_nonphysical_parent_or_insufficient_source_space_refuses(self):
        own, policy, selected = declared(); location = corpus.plan(own, policy, selected, Path('output'))
        with patch.object(Path, 'exists', return_value=False), patch.object(Path, 'is_symlink', return_value=False), \
             patch.object(Path, 'is_junction', return_value=True):
            with self.assertRaises(ValueError): corpus.preflight(location)
        with patch.object(Path, 'exists', return_value=False), patch.object(Path, 'is_symlink', return_value=False), \
             patch.object(Path, 'is_junction', return_value=False), patch.object(Path, 'is_dir', return_value=True), \
             patch.object(Path, 'resolve', autospec=True, side_effect=lambda path, **kw: path), \
             patch.object(corpus.shutil, 'disk_usage', return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(ValueError, 'source_disk_space'): corpus.preflight(location)

    def sample(self, root):
        scope = root/'private-source'; scope.mkdir()
        paths = {'Tests/Integration/private.cpp': b'// private\n',
                 'Bin/'+corpus.BIN_BASE+'P7/private.json': b'{}\n'}
        for name, raw in paths.items():
            path = scope/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
        location = dict(directory=scope, external_to_build_output=True, contract=dict(maximum_source_bytes=512*corpus.MIB))
        cpp = {'Tests/Integration/private.cpp': corpus.record(scope/'Tests/Integration/private.cpp')}
        bins = {corpus.BIN_BASE+'P7/private.json': corpus.record(scope/'Bin'/corpus.BIN_BASE/'P7/private.json')}
        return location, cpp, bins

    def test_07_every_source_byte_is_checked_and_extra_missing_changed_members_refused(self):
        for mode in ('clean', 'extra', 'missing', 'changed'):
            with tempfile.TemporaryDirectory() as temporary:
                location, cpp, bins = self.sample(Path(temporary)); scope = location['directory']
                if mode == 'extra': (scope/'unexpected.txt').write_bytes(b'extra')
                elif mode == 'missing': (scope/'Tests/Integration/private.cpp').unlink()
                elif mode == 'changed': (scope/'Tests/Integration/private.cpp').write_bytes(b'changed\n')
                if mode == 'clean':
                    result = corpus.inventory(location, cpp, bins)
                    self.assertEqual(result['source_files'], 2); self.assertFalse(result['scientific_P7_admitted'])
                else:
                    with self.subTest(mode=mode), self.assertRaises(ValueError): corpus.inventory(location, cpp, bins)

    def test_08_external_sources_remain_in_total_output_budget(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); output = root/'build'; output.mkdir(); (output/'private.obj').write_bytes(b'1234')
            location, cpp, bins = self.sample(root); observed = corpus.inventory(location, cpp, bins)
            self.assertEqual(corpus.total_output_bytes(output, observed), 4+sum(row['bytes'] for row in [*cpp.values(), *bins.values()]))
            self.assertEqual(corpus.total_output_bytes(output, None), 4)
            location['contract']['maximum_source_bytes'] = 1
            with self.assertRaisesRegex(ValueError, 'source_bytes_exceed'): corpus.inventory(location, cpp, bins)

    def test_09_invalid_namespace_is_rejected_by_real_builder_before_resource_or_output(self):
        own, policy, selected = declared(); policy['common_corpus']['directory'] = r'E:\wrong'
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)/'build'
            with patch.object(extension, 'extension_sources', return_value=selected), \
                 patch.object(extension, 'resource_admission', side_effect=AssertionError('resource reached')):
                with self.assertRaises(ValueError): extension.build(own, policy, output, None, None, None)
            self.assertFalse(output.exists())

    def test_10_valid_namespace_reaches_resource_check_without_creating_common_source(self):
        own, policy, selected = declared()
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)/'build'
            with patch.object(extension, 'extension_sources', return_value=selected), \
                 patch.object(corpus, 'preflight') as namespace, \
                 patch.object(extension, 'resource_admission', side_effect=RuntimeError('resource reached')):
                with self.assertRaisesRegex(RuntimeError, 'resource reached'): extension.build(own, policy, output, None, None, None)
            self.assertEqual(namespace.call_args.args[0]['directory'], Path(policy['common_corpus']['directory']))
            self.assertFalse(output.exists())

    def test_11_compiler_core_identity_detects_helper_mutation(self):
        raw = Path(extension.__file__).read_bytes()
        checked = corpus.compiler_core_unchanged(raw, raw)
        self.assertEqual(checked['compiler_functions'], 9)
        changed = raw.replace(b'def run_command(arguments, output, stem, environment, cwd):',
                              b'def run_command(arguments, output, stem, environment, cwd):\n    raise RuntimeError("mutation")', 1)
        with self.assertRaisesRegex(ValueError, 'compiler_function_changed_run_command'):
            corpus.compiler_core_unchanged(changed, raw)

    def test_12_compile_link_execution_prefix_cannot_be_changed(self):
        raw = Path(extension.__file__).read_bytes()
        changed = raw.replace(b"assert compiled['returncode'] == 0 and obj.is_file(), 'native_TU_compile_failed'",
                              b"assert compiled['returncode'] == 0 and obj.is_file() and False, 'native_TU_compile_failed'", 1)
        self.assertNotEqual(changed, raw)
        with self.assertRaisesRegex(ValueError, 'compiler_link_execution_prefix_changed'):
            corpus.compiler_core_unchanged(changed, raw)


if __name__ == '__main__': unittest.main()
