"""Role/path/capture counterexamples; no files, models or existing tests run."""
import copy
from pathlib import PureWindowsPath
import unittest

import full_bound_p7_artifacts as artifacts
from Scripts.StructTrain.AxoneTimeLearner.test_full_bound_p7_artifacts import fixture as build_fixture
from Scripts.StructTrain.AxoneTimeLearner import p7_control_runtime_bridge as bridge
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity, digest_json


def record(path,size,sha):return dict(path=str(path),size=size,sha256=sha*64)


def fixture():
    unused,build,closure = build_fixture()
    sdk = PureWindowsPath('C:/Projects/nmsdk-axone-sdks')/build['root_commit'][:8]
    root = bridge.ARTIFACT_RUNTIME
    inventory = {bridge.EXE:dict(bytes=3,sha256='c'*64),
        'NeuroModelerConsole.ini':dict(bytes=5,sha256='e'*64),'qt.conf':dict(bytes=1,sha256='f'*64),
        'Qt5Core.dll':dict(bytes=2,sha256='d'*64),'platforms/qoffscreen.dll':dict(bytes=4,sha256='1'*64)}
    base = dict(CMAKE_CXX_COMPILER=r'C:\Tools\cl.exe',CMAKE_BUILD_TYPE='Release',
                CMAKE_CXX_FLAGS='/DWIN32',CMAKE_CXX_FLAGS_RELEASE='/O2 /DNDEBUG',CMAKE_EXE_LINKER_FLAGS='/machine:x64')
    flags = dict(base,closed_build_proof_sha256='4'*64,closed_build_owner_sha256='5'*64,
        source_corpus_inventory_sha256='6'*64,linked_inventory_sha256='7'*64,artifact_controller_sha256='8'*64)
    manifest = artifacts.manifest(proof=build,execution_closure=closure,
        executable=record(root/bridge.EXE,3,'c'),app_ini=record(root/'NeuroModelerConsole.ini',5,'e'),
        compiler=record(r'C:\Tools\cl.exe',6,'a'),
        libraries=[record(root/name,row['bytes'],row['sha256'][0]) for name,row in inventory.items() if name.endswith('.dll')],
        backend=record(sdk/'Scripts/StructTrain/TimeLearner/windows_process.py',7,'b'),flags=flags,
        auxiliary={'qt.conf':record(root/'qt.conf',1,'f')},
        loader_environment=dict(PATH=str(root)+r';C:\Windows\System32',QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'),
        identity=runtime_content_identity,digest=digest_json)
    admission = dict(complete=True,physical_inputs_rechecked=True,required_linked_ids=16751,
        runtime_fingerprint=manifest['runtime_fingerprint'],runtime_inventory=inventory,
        execution_source_identity=build['execution_source_identity'],compiler_executed=False,
        executable_invoked=False,models_executed=False,native_execution_allowed=False,scientific_P7_admitted=False)
    args = dict(base_flags=base,supervisor=record(sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',8,'3'),
                compiler_info=record(r'C:\Build\CMakeFiles\3.29.2\CMakeCXXCompiler.cmake',9,'2'))
    return manifest,admission,build,args


def context():
    manifest,admission,build,args = fixture()
    return bridge.admit_artifact(manifest,admission,build,**args)


def private(case='serial_0',family='f'*12):
    suffix = 's0' if case == 'serial_0' else 'p'+case.split('_')[1]
    return str(bridge.D/'Runtime'/('p7wc-'+'a'*8+'-'+family+'-'+suffix+'-01'))


def environment():
    return dict(PATH=r'C:\Tools\Git;C:\Windows\System32',QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen')


def gate(ctx,case='serial_0'):
    return bridge.prospective_gate(ctx,private(case),loader_environment=environment())


def resign(manifest):
    manifest['runtime_identity'] = runtime_content_identity(manifest)
    manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])


def captures(manifest):
    boundary = [manifest['executable'],manifest['resolved_libraries'][0]]
    loaded = [*boundary,*manifest['resolved_libraries'][1:],record(r'C:\Windows\System32\kernel32.dll',10,'9')]
    return copy.deepcopy(boundary),copy.deepcopy(loaded)


class P7ControlRuntimeBridgeTests(unittest.TestCase):
    def test_artifact_and_control_keep_distinct_valid_fingerprints_and_original_inputs(self):
        m,a,b,args = fixture();before = copy.deepcopy((m,a,b,args))
        ctx = bridge.admit_artifact(m,a,b,**args);rt = gate(ctx)
        result = bridge.gate_binding(ctx,rt,ctx['runtime_inventory'])
        self.assertNotEqual(result['artifact_fingerprint'],result['control_fingerprint'])
        self.assertEqual((m,a,b,args),before)
        self.assertFalse(ctx['native_execution_authorized'])
        self.assertFalse(result['native_execution_verified'])
        self.assertFalse(result['scientific_P7_admitted'])

    def test_minimal_test_runtime_does_not_require_console_executable(self):
        ctx = context()
        self.assertNotIn('NeuroModelerConsole.exe',ctx['runtime_inventory'])
        self.assertTrue(bridge.gate_binding(ctx,gate(ctx),ctx['runtime_inventory'])['complete'])

    def test_partial_listing_or_model_executing_build_cannot_supply_context(self):
        for mode in ('listing','model','artifact','cpp_origin'):
            m,a,b,args = fixture()
            if mode == 'listing':b['linked_bound_p7_inventory']['scientific_cases'] = 54
            elif mode == 'model':b['model_calculate_calls'] = 1
            elif mode == 'artifact':a['models_executed'] = True
            else:b['compiled_test_source_origin']['cpp_tree_oid'] = '0'*40
            with self.assertRaises(ValueError):bridge.admit_artifact(m,a,b,**args)

    def test_all_six_library_links_are_bound_including_frozen_pulse_version(self):
        m,a,b,args = fixture();source = m['source_closure']['Libraries/Nmsdk-PulseLib']
        source.update(head='d49712ed16573205f2a53e7b7af88312f5d8dd46',recorded_gitlink='d49712ed16573205f2a53e7b7af88312f5d8dd46')
        with self.assertRaisesRegex(ValueError,'six_library'):bridge.admit_artifact(m,a,b,**args)

    def test_unchanged_hash_multiset_cannot_hide_swapped_dll_roles(self):
        ctx = context();rt = gate(ctx);before = rt['runtime_fingerprint']
        left,right = rt['resolved_libraries'];left['sha256'],right['sha256'] = right['sha256'],left['sha256']
        resign(rt);self.assertEqual(rt['runtime_fingerprint'],before)
        with self.assertRaisesRegex(ValueError,'dll_roster'):bridge.gate_binding(ctx,rt,ctx['runtime_inventory'])

    def test_compiler_backend_and_semantic_flags_cannot_change(self):
        for mode in ('compiler','backend','flags'):
            ctx = context();rt = gate(ctx)
            if mode == 'compiler':rt['compiler']['sha256'] = '0'*64
            elif mode == 'backend':rt['windows_backend']['path'] = r'C:\Other\windows_process.py'
            else:rt['build_flags']['CMAKE_CXX_FLAGS_RELEASE'] = '/Od'
            resign(rt)
            with self.assertRaisesRegex(ValueError,'declared_projection'):bridge.gate_binding(ctx,rt,ctx['runtime_inventory'])

    def test_qt_conf_cannot_change_even_though_legacy_identity_omits_it(self):
        ctx = context();rt = gate(ctx);changed = copy.deepcopy(ctx['runtime_inventory'])
        changed['qt.conf']['sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError,'inventory_changed'):bridge.gate_binding(ctx,rt,changed)

    def test_unknown_artifact_or_gate_flags_are_not_silently_discarded(self):
        m,a,b,args = fixture();m['build_flags']['unknown_numeric_mode'] = 'on';resign(m)
        a['runtime_fingerprint'] = m['runtime_fingerprint']
        with self.assertRaisesRegex(ValueError,'unknown_extensions'):bridge.admit_artifact(m,a,b,**args)
        ctx = context();rt = gate(ctx);rt['build_flags']['unknown_numeric_mode'] = 'on';resign(rt)
        with self.assertRaisesRegex(ValueError,'declared_projection'):bridge.gate_binding(ctx,rt,ctx['runtime_inventory'])

    def test_common_corpus_directory_is_bound_to_actual_compiled_bin(self):
        m,a,b,args = fixture();m['build_flags']['common_corpus_directory'] = r'C:\Projects\axp7-ffffffffffff-01';resign(m)
        a['runtime_fingerprint'] = m['runtime_fingerprint']
        with self.assertRaisesRegex(ValueError,'compiled_context'):bridge.admit_artifact(m,a,b,**args)

    def test_reordered_library_declarations_keep_original_bytes_and_bind_relative_roles(self):
        ctx = context();rt = gate(ctx);rt['resolved_libraries'].reverse();before = copy.deepcopy(rt)
        self.assertTrue(bridge.gate_binding(ctx,rt,ctx['runtime_inventory'])['complete'])
        self.assertEqual(rt,before)

    def test_source_closure_cannot_be_substituted_behind_same_runtime_fingerprint(self):
        ctx = context();rt = gate(ctx);before = rt['runtime_fingerprint']
        rt['source_closure']['Bin'].update(head='e'*40,recorded_gitlink='e'*40)
        resign(rt);self.assertEqual(before,rt['runtime_fingerprint'])
        with self.assertRaisesRegex(ValueError,'declared_projection'):bridge.gate_binding(ctx,rt,ctx['runtime_inventory'])

    def test_loader_difference_is_recorded_without_claiming_environment_identity(self):
        ctx = context();rt = gate(ctx)
        result = bridge.gate_binding(ctx,rt,ctx['runtime_inventory'])
        self.assertNotEqual(ctx['artifact_loader_environment'],result['loader_environment'])
        self.assertFalse(result['loader_environment_identity_claimed'])
        rt['loader_environment']['QT_QPA_PLATFORM'] = None
        with self.assertRaisesRegex(ValueError,'loader_environment'):bridge.gate_binding(ctx,rt,ctx['runtime_inventory'])

    def test_captured_private_dll_and_system_modules_keep_point_in_time_scope(self):
        ctx = context();rt = gate(ctx);boundary,loaded = captures(rt)
        result = bridge.captured_files(ctx,rt,ctx['runtime_inventory'],boundary,loaded)
        self.assertTrue(result['point_in_time_loaded_content_bound'])
        self.assertFalse(result['lifetime_loader_closure_attested'])
        self.assertTrue(result['declared_files_not_observed'])

    def test_same_dll_hash_from_foreign_location_is_rejected(self):
        ctx = context();rt = gate(ctx);boundary,loaded = captures(rt)
        loaded[-2]['path'] = str(PureWindowsPath('E:/OtherExperiment')/PureWindowsPath(loaded[-2]['path']).name)
        with self.assertRaisesRegex(ValueError,'foreign_location'):
            bridge.captured_files(ctx,rt,ctx['runtime_inventory'],boundary,loaded)

    def test_missing_boundary_duplicate_module_or_changed_loaded_bytes_rejected(self):
        for mode in ('missing','duplicate','changed'):
            ctx = context();rt = gate(ctx);boundary,loaded = captures(rt)
            if mode == 'missing':loaded.pop(1)
            elif mode == 'duplicate':loaded.append(copy.deepcopy(loaded[1]))
            else:loaded[1]['sha256'] = '0'*64
            with self.assertRaises(ValueError):bridge.captured_files(ctx,rt,ctx['runtime_inventory'],boundary,loaded)

    def test_all_eleven_distinct_copies_required_for_whole_runtime_bridge(self):
        ctx = context();controls = {}
        for case in bridge.CASES:
            rt = gate(ctx,case);boundary,loaded = captures(rt)
            controls[case] = dict(manifest=rt,inventory=ctx['runtime_inventory'],boundary=boundary,loaded=loaded)
        result = bridge.all_controls(ctx,controls)
        self.assertEqual(result['actual_control_manifests_read'],11)
        self.assertTrue(result['lifecycle_and_independent_parity_still_required'])
        self.assertFalse(result['native_execution_verified'])
        controls.pop('parallel_9')
        with self.assertRaisesRegex(ValueError,'serial_plus_ten'):bridge.all_controls(ctx,controls)

    def test_runtime_alias_or_mixed_control_family_is_rejected(self):
        ctx = context();controls = {}
        for case in bridge.CASES:
            rt = gate(ctx,case);boundary,loaded = captures(rt)
            controls[case] = dict(manifest=rt,inventory=ctx['runtime_inventory'],boundary=boundary,loaded=loaded)
        controls['parallel_1'] = controls['parallel_0']
        with self.assertRaisesRegex(ValueError,'distinct_correct'):bridge.all_controls(ctx,controls)
        rt = bridge.prospective_gate(ctx,private('parallel_1','0'*12),loader_environment=environment())
        boundary,loaded = captures(rt)
        controls['parallel_1'] = dict(manifest=rt,inventory=ctx['runtime_inventory'],boundary=boundary,loaded=loaded)
        with self.assertRaisesRegex(ValueError,'one_control_runtime_family'):bridge.all_controls(ctx,controls)


if __name__ == '__main__':unittest.main()
