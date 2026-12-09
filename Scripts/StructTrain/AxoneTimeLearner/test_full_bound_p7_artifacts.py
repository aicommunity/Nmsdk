"""Artifact and backend counterexamples, using explicit non-scientific fixtures."""
import copy
import unittest

import full_bound_p7_artifacts as artifacts
import full_bound_p7_build as full
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity, digest_json


def reference(path): return dict(path=str(path), bytes=1, sha256='a'*64)
def runtime_record(path, size=1, sha='c'*64): return dict(path=str(path), size=size, sha256=sha)


def fixture():
    own = dict(root_commit='a'*40, bin_commit='b'*40)
    base = dict(root=dict(head=full.BASE_ROOT, status=''),
                Bin=dict(head='e079fc8d44b29ae2434548ba9eafe65a06f2b8a9',
                         recorded_gitlink='e079fc8d44b29ae2434548ba9eafe65a06f2b8a9', status=''))
    base.update({name: dict(head=sha, recorded_gitlink=sha, status='') for name, sha in full.LIBRARIES.items()})
    execution = copy.deepcopy(base); execution['root']['head'] = own['root_commit']
    execution['Bin'].update(head=own['bin_commit'], recorded_gitlink=own['bin_commit'])
    identity = full.execution_identity(own, execution, base)
    proof = dict(kind='axone_composite_native_test_extension_build', complete=True, finished=True,
        base_sdk_unchanged=True, base_build_inputs_unchanged=True, new_native_TU_compiled=True,
        new_executable_linked=True, actual_closed410_source_readback=True,
        actual_closed375_handoff_readback=True, actual_full_bound_compile_completed=True,
        runtime_artifact_and_actual1plus10_still_required=True, models_executed=False,
        test_bodies_executed=False, training_performed=False, calibration_performed=False,
        full_P7_accepted=False, scientific_P7_admitted=False, model_calculate_calls=0,
        compiled_base_root=full.BASE_ROOT, wrapper_producer_root=own['root_commit'], **own,
        execution_source_identity=identity,
        compiled_test_source_origin=dict(cpp_root_commit='4bd84ca765e4967d3cc3cab9c016a2702af1ff8e',
            cpp_tree_oid='7be5429f03512cf3de779e35a6e3b6aa5f4e2719', control_root_commit=own['root_commit'],
            bin_commit=own['bin_commit'], frozen_cpp_scope_reused=True),
        linked_bound_p7_inventory=dict(complete=True, scientific_cases=16740, control_cases=11,
            total_cases=16751, test_bodies_executed=False, scientific_P7_admitted=False),
        executable=dict(path=str(artifacts.BUILD/'runtime'/artifacts.EXE), bytes=3, sha256='c'*64),
        materialized_source_directory=r'C:\Projects\axp7-bbbbbbbbbbbb-01')
    owner = dict(complete=True, finished=True, models_executed=False, scientific_P7_admitted=False,
        verification=reference(artifacts.PROOF), owned_job=dict(execution='completed', validity='valid',
            returncode=0, all_processes_closed=True, descendants_terminated=False,
            process_times=dict(creation_filetime='123'), job_name='fixture-job'))
    documents = {str(artifacts.OWNER): owner, str(artifacts.PROOF): proof,
                 str(artifacts.JOB_IDENTITY): dict(creation_filetime='123', pid=1, job_name='fixture-job')}
    return documents, proof, execution


class FullBoundP7Artifacts(unittest.TestCase):
    def gate(self, documents=None):
        if documents is None: documents, unused, unused2 = fixture()
        return artifacts.closed_build(reference(artifacts.OWNER), reference(artifacts.JOB_IDENTITY),
                                      lambda ref: documents[ref['path']])

    def test_01_closed_owner_proof_and_original_worker_are_bound(self):
        gate = self.gate(); self.assertEqual(len(gate['records']), 3)
        self.assertEqual(gate['worker_identity']['creation_filetime'], '123')
        self.assertFalse(gate['compiler_executed']); self.assertFalse(gate['scientific_P7_admitted'])

    def test_02_failed_forced_live_and_incomplete_owner_refused(self):
        for key, value in (('execution', 'running'), ('returncode', 1), ('all_processes_closed', False),
                           ('descendants_terminated', True)):
            documents, unused, unused2 = fixture(); documents[str(artifacts.OWNER)]['owned_job'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): self.gate(documents)

    def test_03_different_kernel_creation_cannot_supply_build(self):
        documents, unused, unused2 = fixture(); documents[str(artifacts.JOB_IDENTITY)]['creation_filetime'] = '124'
        with self.assertRaisesRegex(ValueError, 'worker_identity'): self.gate(documents)

    def test_04_models_test_bodies_and_reduced_case_counts_refused(self):
        for mode in ('model', 'body', 'ids'):
            documents, proof, unused = fixture()
            if mode == 'model': proof['model_calculate_calls'] = 1
            elif mode == 'body': proof['test_bodies_executed'] = True
            else: proof['linked_bound_p7_inventory']['scientific_cases'] = 54
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.gate(documents)

    def test_05_current_whole_tests_cannot_replace_frozen373_origin(self):
        documents, proof, unused = fixture(); proof['compiled_test_source_origin']['cpp_root_commit'] = 'e'*40
        with self.assertRaisesRegex(ValueError, 'frozen373'): self.gate(documents)

    def test_06_unrelated_executable_path_is_refused(self):
        documents, proof, unused = fixture(); proof['executable']['path'] = r'C:\other.exe'
        with self.assertRaisesRegex(ValueError, 'executable'): self.gate(documents)

    def roster(self):
        base = {'Qt5Core.dll': dict(bytes=3, sha256='d'*64),
                'NeuroModelerConsole.ini': dict(bytes=2, sha256='e'*64), 'qt.conf': dict(bytes=1, sha256='f'*64)}
        exe = dict(bytes=3, sha256='c'*64)
        return base, dict(base, **{artifacts.EXE: exe}), exe

    def test_07_exact_DLL_startup_and_executable_roster(self):
        base, actual, exe = self.roster(); self.assertEqual(artifacts.runtime_members(base, actual, exe), actual)

    def test_08_added_missing_or_changed_runtime_member_refused(self):
        for mode in ('extra', 'missing', 'changed'):
            base, actual, exe = self.roster()
            if mode == 'extra': actual['foreign.dll'] = exe
            elif mode == 'missing': actual.pop('qt.conf')
            else: actual['Qt5Core.dll'] = exe
            with self.subTest(mode=mode), self.assertRaises(ValueError): artifacts.runtime_members(base, actual, exe)

    def test_09_runtime_relative_path_escape_is_refused(self):
        for name in ('../foreign.dll', 'x//foreign.dll', 'x\\foreign.dll', 'x:foreign.dll'):
            base, actual, exe = self.roster(); base[name] = exe; actual[name] = exe
            with self.subTest(name=name), self.assertRaises(ValueError): artifacts.runtime_members(base, actual, exe)

    def arguments(self):
        unused, proof, execution = fixture(); runtime = artifacts.BUILD/'runtime'
        return dict(proof=proof, execution_closure=execution,
            executable=runtime_record(runtime/artifacts.EXE, 3), app_ini=runtime_record(runtime/'NeuroModelerConsole.ini'),
            compiler=runtime_record(r'C:\toolchain\cl.exe'), libraries=[runtime_record(runtime/'Qt5Core.dll')],
            backend=runtime_record('C:/Projects/nmsdk-axone-sdks/aaaaaaaa/Scripts/StructTrain/TimeLearner/windows_process.py'),
            flags={}, auxiliary={'qt.conf': runtime_record(runtime/'qt.conf')}, loader_environment={},
            identity=runtime_content_identity, digest=digest_json)

    def test_10_backend_is_bound_before_identity_and_fingerprint(self):
        arguments = self.arguments(); calls = []
        def identity(manifest):
            calls.append(manifest['build_flags']['windows_backend_sha256'])
            self.assertEqual(manifest['windows_backend'], arguments['backend'])
            return runtime_content_identity(manifest)
        arguments['identity'] = identity
        result = artifacts.manifest(**arguments)
        self.assertEqual(calls, ['c'*64]); self.assertEqual(result['runtime_fingerprint'], digest_json(result['runtime_identity']))

    def test_11_conflicting_backend_flag_refused_before_identity(self):
        arguments = self.arguments(); arguments['flags'] = dict(windows_backend_sha256='e'*64)
        arguments['identity'] = lambda _: self.fail('identity reached')
        with self.assertRaisesRegex(ValueError, 'conflicting_backend'): artifacts.manifest(**arguments)

    def test_12_compiled_base_backend_path_cannot_replace_execution_backend(self):
        arguments = self.arguments()
        arguments['backend']['path'] = 'C:/Projects/nmsdk-axone-sdks/686dbaf1/Scripts/StructTrain/TimeLearner/windows_process.py'
        with self.assertRaisesRegex(ValueError, 'backend_path'): artifacts.manifest(**arguments)

    def test_13_wrong_execution_closure_cannot_be_used_for_manifest(self):
        arguments = self.arguments(); arguments['execution_closure']['root']['head'] = 'e'*40
        with self.assertRaisesRegex(ValueError, 'source_closure'): artifacts.manifest(**arguments)

    def test_14_runtime_DLL_or_startup_path_outside_roster_refused(self):
        for key in ('library', 'ini'):
            arguments = self.arguments()
            if key == 'library': arguments['libraries'][0]['path'] = r'C:\foreign.dll'
            else: arguments['app_ini']['path'] = r'C:\foreign.ini'
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'runtime_records'):
                artifacts.manifest(**arguments)

    def test_15_backend_changes_identity_without_mutating_input_flags(self):
        arguments = self.arguments(); before = copy.deepcopy(arguments['flags'])
        first = artifacts.manifest(**arguments); arguments['backend']['sha256'] = 'd'*64
        second = artifacts.manifest(**arguments)
        self.assertNotEqual(first['runtime_fingerprint'], second['runtime_fingerprint'])
        self.assertEqual(arguments['flags'], before)

    def test_16_artifact_manifest_preserves_unobserved_loader_and_false_science(self):
        result = artifacts.manifest(**self.arguments())
        self.assertIsNone(result['loaded_process_files'])
        self.assertEqual(result['build_flags']['scientific_P7_admitted'], 'false')
        self.assertEqual(result['build_flags']['full_current_sdk_rebuilt'], 'false')
        self.assertEqual(result['build_flags']['compiled_base_root'], full.BASE_ROOT)


if __name__ == '__main__': unittest.main()
