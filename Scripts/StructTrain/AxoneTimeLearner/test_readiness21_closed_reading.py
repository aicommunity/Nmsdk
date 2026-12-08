"""Pure retained-record fault fixtures; these do not admit or execute a Native."""
import copy
from pathlib import Path, PureWindowsPath
import tempfile
import unittest

import readiness21_closed_reading as c
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity, digest_json


class ClosedReading(unittest.TestCase):
    def setUp(self):
        self.expected = ('Suite.First','Suite.Second')
        self.policy = dict(compiled_root='a'*40,node_runtime=r'C:\AX\runtime',node_sdk=r'C:\AX\sdk',
            node_output=r'C:\AX\out',native_pid=5712,native_creation_filetime='100',
            native_controller_sha256='1'*64,native_launch_policy_sha256='2'*64,original_recipe_record=dict(sha256='3'*64))
        def row(path,sha):return dict(path=path,size=10,sha256=sha*64)
        self.template = dict(schema_version=2,source_closure=dict(root=dict(head='a'*40)),
            executable=row(r'E:\origin\native.exe','4'),app_ini=row(r'E:\origin\native.ini','5'),
            compiler=row(r'E:\compiler\cl.exe','6'),windows_backend=row(r'E:\sdk\Scripts\StructTrain\TimeLearner\windows_process.py','7'),
            resolved_libraries=[row(r'E:\origin\test.dll','8')],build_flags=dict(CMAKE_BUILD_TYPE='Release'),loaded_process_files=None)
        self.runtime = copy.deepcopy(self.template)
        self.runtime.update(compiled_origin_compiler=copy.deepcopy(self.template['compiler']),
            compiled_origin_build_flags=copy.deepcopy(self.template['build_flags']),compiler_provenance_copy_only=True,
            windows_source_root=self.policy['node_sdk'])
        for key in ('executable','app_ini'):
            self.runtime[key]['path'] = str(PureWindowsPath(self.policy['node_runtime'])/PureWindowsPath(self.template[key]['path']).name)
        self.runtime['compiler']['path'] = r'C:\AX\compiler\cl.exe'
        self.runtime['windows_backend']['path'] = r'C:\AX\sdk\Scripts\StructTrain\TimeLearner\windows_process.py'
        self.runtime['resolved_libraries'][0]['path'] = r'C:\AX\runtime\test.dll'
        self.runtime['build_flags'].update(axon_supervisor_sha256='1'*64,portable_policy_sha256='2'*64,original_recipe_sha256='3'*64)
        self.runtime['runtime_identity'] = runtime_content_identity(self.runtime)
        self.runtime['runtime_fingerprint'] = self.policy['runtime_fingerprint'] = digest_json(self.runtime['runtime_identity'])
        self.identity = dict(pid=5712,creation_filetime='100',job_name='Local\\real-job',
            executable=self.runtime['executable']['path'],runtime_fingerprint=self.runtime['runtime_fingerprint'],suspended_until_limits_applied=True)
        self.process = dict(kind='timelearner_windows_process_result',schema_version=1,all_processes_closed=True,
            process_times=dict(creation_filetime='100',exit_filetime='200'),child_resumed=True,job_name='Local\\real-job',
            validity='valid',runtime_provenance='loaded_files_captured',cooperative_capture='completed',
            execution='completed',returncode=0,descendants_terminated=False)
        self.request = dict(runtime=copy.deepcopy(self.runtime),job_name='Local\\real-job',maximum_wall_seconds=86400,
            memory_bytes=8*1024**3,maximum_processes=8,working_directory=self.policy['node_runtime'],arguments=['--gtest_filter='+':'.join(self.expected),
            r'--gtest_output=xml:C:\AX\out\native-gate\native.xml','--timelearner-capture-directory',r'C:\AX\out\native-gate\process'])
        self.spec = dict(kind='timelearner_native_test_gate',schema_version=7,expected_test_ids=list(self.expected),
            cooperative_runtime_capture=True,maximum_wall_seconds=86400,process_limits=dict(memory_bytes=8*1024**3,maximum_processes=8),
            source_root=self.policy['node_sdk'],runtime_manifest=r'C:\AX\out\runtime.json')
        self.ready = dict(kind='native_runtime_capture_ready',schema_version=2,pid=5712,creation_filetime='100')
        self.ack = {**self.ready,'kind':'native_runtime_capture_ack'}
        self.boundary = [copy.deepcopy(self.runtime['executable']),*copy.deepcopy(self.runtime['resolved_libraries'])]

    def runtime_check(self):
        return c.runtime_binding(self.runtime,self.template,self.policy,runtime_content_identity,digest_json)

    def process_check(self):
        return c.process_binding(self.process,self.identity,self.request,self.spec,self.runtime,self.policy,self.expected)

    def capture_check(self,loaded=None):
        return c.capture_binding(self.process,self.identity,self.ready,self.ack,self.boundary,
                                 self.boundary if loaded is None else loaded,self.runtime)

    def xml(self,body):
        temporary = tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        path = Path(temporary.name)/'native.xml'
        if body is not None:path.write_text(body,encoding='utf-8')
        return c.junit_reading(path,self.expected,audit_junit)

    def complete_xml(self,failed=False):
        return '<testsuites tests="2" failures="'+str(int(failed))+'" errors="0"><testsuite>'+''.join(
            '<testcase classname="Suite" name="'+name+'" status="run" result="completed">'+
            ('<failure message="actual failure"/>' if failed and name=='First' else '')+'</testcase>'
            for name in ('First','Second'))+'</testsuite></testsuites>'

    def test_01_remapped_contents_bind_without_node_paths_existing(self):
        self.assertFalse(self.runtime_check()['node_path_existence_checked_on_server15'])

    def test_02_changed_compiled_file_refused(self):
        self.runtime['executable']['sha256'] = 'f'*64
        with self.assertRaisesRegex(ValueError,'compiled_file_changed'):self.runtime_check()

    def test_03_changed_source_origin_refused(self):
        self.runtime['source_closure']['root']['head'] = 'b'*40
        with self.assertRaisesRegex(ValueError,'source_origin'):self.runtime_check()

    def test_04_original_request_identity_binds(self):
        self.assertEqual(self.process_check()['actual_pid'],5712)

    def test_05_pid_reuse_refused(self):
        self.identity['creation_filetime'] = '101'
        with self.assertRaisesRegex(ValueError,'native_identity'):self.process_check()

    def test_06_split_filter_refused(self):
        self.request['arguments'][0] = '--gtest_filter=Suite.First'
        with self.assertRaisesRegex(ValueError,'exact_unsplit_filter'):self.process_check()

    def test_07_changed_native_limits_refused(self):
        self.request['maximum_wall_seconds'] = 1
        with self.assertRaisesRegex(ValueError,'original_native_limits'):self.process_check()

    def test_08_saved_capture_is_point_in_time_only(self):
        self.assertTrue(self.capture_check()['complete'])
        self.assertFalse(self.capture_check()['lifetime_loader_closure_attested'])

    def test_09_foreign_capture_ack_refused(self):
        self.ack['pid'] = 5713
        with self.assertRaisesRegex(ValueError,'capture_handshake'):self.capture_check()

    def test_10_changed_loaded_file_refused(self):
        loaded = copy.deepcopy(self.boundary);loaded[0]['sha256'] = 'f'*64
        with self.assertRaisesRegex(ValueError,'boundary_not_retained'):self.capture_check(loaded)

    def test_11_missing_executable_refused(self):
        self.boundary = self.boundary[1:]
        with self.assertRaisesRegex(ValueError,'loaded_executable'):self.capture_check()

    def test_12_complete_junit_is_independently_read(self):
        reading = self.xml(self.complete_xml())
        self.assertTrue(reading['complete']);self.assertTrue(reading['all_tests_passed'])

    def test_13_failed_junit_is_complete_negative_data(self):
        reading = self.xml(self.complete_xml(failed=True))
        self.assertTrue(reading['complete']);self.assertFalse(reading['all_tests_passed'])
        self.assertEqual(reading['inventory']['failed_test_ids'],['Suite.First'])

    def test_14_missing_or_malformed_xml_stays_unknown(self):
        for body in (None,'<testsuites><testcase'):
            reading = self.xml(body)
            self.assertFalse(reading['complete']);self.assertIsNone(reading['all_tests_passed'])
            self.assertIsNone(reading['failed_test_ids'])

    def test_15_partial_case_inventory_stays_incomplete(self):
        body = '<testsuites tests="1" failures="0" errors="0"><testcase classname="Suite" name="First" status="run" result="completed"/></testsuites>'
        reading = self.xml(body)
        self.assertFalse(reading['complete']);self.assertEqual(reading['missing_test_ids'],['Suite.Second'])

    def test_16_negative_process_never_becomes_accepted_engineering(self):
        reading = self.xml(self.complete_xml(failed=True))
        self.process.update(execution='process_error',returncode=1)
        document = dict(complete=True,native_checks_passed=False,models_executed=None,gate=dict(inventory=reading['inventory']))
        result = c.engineering_acceptance(document,self.process,self.capture_check(),reading)
        self.assertFalse(result['engineering_gate_accepted']);self.assertTrue(result['execution_junit_consistent'])
        self.assertFalse(result['full_P8_accepted']);self.assertIsNone(result['original_models_executed'])


if __name__ == '__main__':unittest.main()
