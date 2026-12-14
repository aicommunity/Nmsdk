"""Cross-document process counterexamples; no OS job or native model is created."""
import copy
import unittest

from scoped_native_process_reading import audit_process_binding


def fixture():
    source = r'C:\Projects\sdk'
    runtime = dict(schema_version=2, windows_source_root=source,
                   executable=dict(path=r'E:\runtime\Test.exe', sha256='e'*64, size=1),
                   windows_backend=dict(path=source+r'\Scripts\StructTrain\TimeLearner\windows_process.py',
                                        sha256='b'*64, size=2),
                   build_flags=dict(windows_backend_sha256='b'*64), runtime_fingerprint='f'*64)
    limits = dict(memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=28800)
    expected = ['Calibration.One', 'Feedback.Two']
    pid, ft, name = 321, '134412345678901234', r'Local\ScopedJob'
    gate = r'E:\attempt\native-gate'
    manifest = r'E:\metadata\runtime.json'
    identity = dict(pid=pid, creation_filetime=ft, job_name=name, suspended_until_limits_applied=True,
                    executable=runtime['executable']['path'], runtime_fingerprint=runtime['runtime_fingerprint'])
    process = dict(kind='timelearner_windows_process_result', schema_version=1, child_resumed=True,
                   all_processes_closed=True, descendants_terminated=False, execution='completed', returncode=0,
                   job_name=name, process_times=dict(creation_filetime=ft, exit_filetime='134412345678901235',
                                                     kernel_time_100ns='1', user_time_100ns='2'))
    request = dict(runtime=copy.deepcopy(runtime), job_name=name, working_directory=r'E:\runtime',
                   arguments=['--gtest_filter='+':'.join(expected), '--gtest_output=xml:'+gate+r'\native.xml',
                              '--timelearner-capture-directory', gate+r'\process'], **limits)
    spec = dict(kind='timelearner_native_test_gate', schema_version=7, expected_test_ids=expected,
                cooperative_runtime_capture=True, artifact_directories={}, source_root=source,
                runtime_manifest=manifest, process_limits={k: limits[k] for k in ('memory_bytes','maximum_processes')},
                maximum_wall_seconds=28800)
    return dict(process=process, identity=identity, request=request, specification=spec, runtime=runtime,
                expected_test_ids=expected, expected_pid=pid, expected_creation_filetime=ft,
                gate_directory=gate, source_root=source, runtime_manifest_path=manifest, native_limits=limits)


class ScopedNativeProcessReadingTests(unittest.TestCase):
    def test_exact_scoped_six_gib_sixteen_process_contract(self):
        value = audit_process_binding(**fixture())
        self.assertEqual(value['native_limits']['memory_bytes'], 6*1024**3)
        self.assertFalse(value['junit_and_scientific_windows_verified_by_this_component'])
        self.assertFalse(value['full_P8_accepted'])

    def test_closed_assertion_failure_retains_accounting_without_claiming_pass(self):
        data = fixture();data['process'].update(execution='process_error', returncode=1)
        value = audit_process_binding(**data)
        self.assertEqual(value['returncode'], 1)
        self.assertFalse(value['native_executed_by_reader'])

    def test_old_readiness_limits_cannot_admit_new_scoped_native(self):
        variants = []
        for field, value in (('memory_bytes', 8*1024**3), ('maximum_processes', 8), ('maximum_wall_seconds', 86400)):
            data = fixture();data['request'][field] = value;variants.append(data)
        data = fixture();data['specification']['process_limits']['memory_bytes'] = 8*1024**3;variants.append(data)
        for data in variants:
            with self.subTest(), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_pid_reuse_and_external_filetime_mismatch_reject(self):
        for field, value in (('pid', 322), ('creation_filetime', '134412345678901233')):
            data = fixture();data['identity'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_exit_before_creation_and_non_numeric_kernel_times_reject(self):
        for field, value in (('exit_filetime', '134412345678901233'), ('user_time_100ns', '-2')):
            data = fixture();data['process']['process_times'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_unclosed_forced_or_unresumed_process_is_not_admitted(self):
        for field, value in (('all_processes_closed', False), ('descendants_terminated', True), ('child_resumed', False)):
            data = fixture();data['process'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_job_record_cannot_be_substituted(self):
        data = fixture();data['request']['job_name'] = 'another'
        with self.assertRaises(ValueError):
            audit_process_binding(**data)

    def test_original_missing_backend_flag_and_rebound_hash_reject(self):
        for value in (None, 'c'*64):
            data = fixture()
            if value is None:del data['runtime']['build_flags']['windows_backend_sha256']
            else:data['runtime']['build_flags']['windows_backend_sha256'] = value
            data['request']['runtime'] = copy.deepcopy(data['runtime'])
            with self.subTest(value=value), self.assertRaises((ValueError, KeyError)):
                audit_process_binding(**data)

    def test_different_executable_or_fingerprint_reject(self):
        for key, value in (('executable', r'E:\other.exe'), ('runtime_fingerprint', 'c'*64)):
            data = fixture();data['identity'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_full_request_runtime_must_equal_published_runtime(self):
        data = fixture();data['request']['runtime']['executable']['sha256'] = 'd'*64
        with self.assertRaises(ValueError):
            audit_process_binding(**data)

    def test_filter_cannot_split_omit_reorder_or_add_a_case(self):
        for text in ('--gtest_filter=Calibration.One', '--gtest_filter=Feedback.Two:Calibration.One',
                     '--gtest_filter=Calibration.One:Feedback.Two:Other.Three'):
            data = fixture();data['request']['arguments'][0] = text
            with self.subTest(text=text), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_capture_and_junit_paths_cannot_escape_native_attempt(self):
        for index, value in ((1, '--gtest_output=xml:E:\\other\\native.xml'), (3, r'E:\other\process')):
            data = fixture();data['request']['arguments'][index] = value
            with self.subTest(index=index), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_source_manifest_and_cooperative_capture_are_bound(self):
        variants = []
        for field, value in (('source_root', r'C:\other'), ('runtime_manifest', r'E:\other.json'),
                             ('cooperative_runtime_capture', False), ('artifact_directories', {'teacher':'foreign'})):
            data = fixture();data['specification'][field] = value;variants.append(data)
        data = fixture();data['runtime']['windows_backend']['path'] = r'C:\other\windows_process.py';variants.append(data)
        for data in variants:
            with self.subTest(), self.assertRaises(ValueError):
                audit_process_binding(**data)
