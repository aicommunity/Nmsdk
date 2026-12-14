"""Synthetic archive faults, with the real frozen recipe; no neural execution."""
import copy
import json
import os
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET
import feedback_first_reference_archive_v2 as a
from test_feedback_first_reference_reading import fixture as window
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json


def encoded(value):return (json.dumps(value,allow_nan=False)+'\n').encode()


def fixture():
    files={}
    def put(name,value):files[name]=encoded(value)
    root='E:/Nmsdk-AxoneTimeLearner-Data/Runtime/ae208e34-first-reference7-projection-02/'
    def rec(name,sha):return dict(path=root+name,size=7,sha256=sha*64)
    exe,ini,dll=rec('Test_PulseLib_StorageComponents.exe','1'),rec('NeuroModelerConsole.ini','2'),rec('Qt5Core.dll','3')
    closure=dict(root=dict(head=a.ROOT,status=''))
    for path,commit in (('Bin',a.BIN),('Libraries/Nmsdk-PulseLib',a.PULSE),('Rdk',a.RDK)):
        closure[path]=dict(recorded_gitlink=commit,head=commit,status='')
    runtime=dict(schema_version=2,source_closure=closure,executable=exe,app_ini=ini,
        resolved_libraries=[dll],compiler=dict(path='C:/SyntheticCompiler/cl.exe',size=7,sha256='4'*64),
        loaded_process_files=None,build_flags=dict(axon_supervisor_sha256=a.GATE_SHA,
            axon_cohort_verifier_sha256=a.HELPER_SHA,axon_cohort_tools_commit=a.TOOLS_ROOT))
    runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
    inventory={Path(v['path']).name:dict(bytes=v['size'],sha256=v['sha256']) for v in (exe,ini,dll)}
    cache=dict(path='C:/SyntheticBuild/CMakeCache.txt',bytes=7,sha256='5'*64)
    artifact=dict(kind='axone_first_reference7_closed_artifact_admission',schema_version=2,finished=True,complete=True,compiled_root=a.ROOT,
        linked_required_inventory=351,targeted_ids=list(a.TESTS),source_closure=closure,runtime_files=inventory,cache=cache,**a.RECOVERY_STATUS)
    first=dict(kind='axone_first_reference7_first_native_claim',schema_version=1,compiled_root_commit=a.ROOT,
        execution_node='AQUA3060',attempt_id=a.ATTEMPT,expected_test_ids=list(a.TESTS),selected_test_id=None,
        original_recipe_record=a.RECIPE,native_limits=dict(maximum_wall_seconds=a.WALL,maximum_memory_bytes=a.MEMORY,maximum_primary_bytes=a.PRIMARY),
        automatic_native_retry_allowed=False,training_requested=False,classification_requested=False,potential_units='arbitrary_model_units',
        created_utc_unix_ns=1,producer_root_commit='a'*40,capacity_admission=dict(kind='axone_main_disk_admission',schema_version=1,
            native_worker_lock_still_required=True,ticket=dict(kind='axone_main_disk_reservation',
            attempt_id=a.ATTEMPT,case_id=a.CASE,root_commit=a.ROOT,storage_id=a.ARCHIVE,volume_serial='CC129017',reserved_bytes=a.PRIMARY)))
    put('first-native-claim.json',first)
    files['source-protocol.json']=Path(os.environ['AXONE_ARCHIVE_RECIPE']).read_bytes()
    junit=ET.Element('testsuites',tests='7',disabled='0',failures='0',errors='0')
    for name in a.TESTS:
        suite,test=name.split('.',1);ET.SubElement(junit,'testcase',classname=suite,name=test,status='run',result='completed')
    files['native-gate/native.xml']=ET.tostring(junit)
    gate=dict(kind='timelearner_native_test_gate_result',validity='valid',inventory=a.junit(files['native-gate/native.xml']),
        assertion_status='passed',execution='completed')
    put('native-gate/result.json',gate)
    put('result.json',dict(kind='axone_server15_native_gate',source_commit=a.ROOT,archive_id=a.ARCHIVE,partition='all',
        selected_test_id=None,expected_cases=7,complete=True,gate=gate,native_checks_passed=True,runtime_fingerprint=runtime['runtime_fingerprint']))
    spec=dict(kind='timelearner_native_test_gate',schema_version=7,expected_test_ids=list(a.TESTS),maximum_wall_seconds=a.WALL,
        process_limits=dict(memory_bytes=a.MEMORY,maximum_processes=8),cooperative_runtime_capture=True,asan_options='',artifact_directories={},
        source_root='C:/Projects/nmsdk-axone-sdks/ae208e34',runtime_manifest=a.ATTEMPT_ROOT+'/runtime.json',
        worker_lock='E:/Nmsdk-AxoneTimeLearner-Data/Locks/native-worker.lock')
    for name in ('gate-specification.json','native-gate/specification.json'):put(name,spec)
    ft='134411352862719479'
    put('native-gate/process/owned-process.json',dict(pid=123,creation_filetime=ft,executable=exe['path'],
        job_name='Local\\Synthetic',runtime_fingerprint=runtime['runtime_fingerprint'],suspended_until_limits_applied=True))
    put('native-gate/process/result.json',dict(kind='timelearner_windows_process_result',validity='valid',all_processes_closed=True,
        descendants_terminated=False,runtime_provenance='loaded_files_captured',cooperative_capture='completed',
        execution='completed',returncode=0,process_times=dict(creation_filetime=ft,exit_filetime=str(int(ft)+1))))
    for kind,name in (('ready','capture-ready'),('ack','capture-ack')):
        put('native-gate/process/'+name+'.json',dict(schema_version=2,pid=123,creation_filetime=ft,kind='native_runtime_capture_'+kind))
    for name in ('limits-before-exec','limits-after'):
        put('native-gate/process/'+name+'.json',dict(flags=0x2208,memory_bytes=a.MEMORY,maximum_processes=8))
    for name in ('runtime.json','native-gate/runtime.json'):put(name,runtime)
    put('resolved-compiler.json',dict(compiler=runtime['compiler'],cache=dict(path=cache['path'],sha256=cache['sha256'],size=cache['bytes'])))
    for name in ('runtime-files-before.json','runtime-files-after.json'):
        put(name,{key:dict(size=row['bytes'],sha256=row['sha256']) for key,row in inventory.items()})
    admission=dict(scope='seven_physical_first_references_only',compiled_root_commit=a.ROOT,runtime_files=inventory,
        source_closure=closure,full_P8_accepted=False,**a.RECOVERY_STATUS)
    for name in ('cohort-foundations-admission-before.json','cohort-foundations-admission-after.json'):put(name,admission)
    for name in ('loaded-files','boundary-loaded-files'):put('native-gate/process/'+name+'.json',[exe,dll])
    put('native-gate/process/request.json',dict(runtime=runtime,memory_bytes=a.MEMORY,maximum_processes=8,working_directory=root,
        maximum_wall_seconds=a.WALL,job_name='Local\\Synthetic',arguments=['--gtest_filter='+':'.join(a.TESTS),
            '--gtest_output=xml:'+a.ATTEMPT_ROOT+'/native-gate/native.xml','--timelearner-capture-directory',a.ATTEMPT_ROOT+'/native-gate/process']))
    for name,gain in zip(a.TESTS,a.numeric.GAINS):
        test=name.split('.',1)[1];prefix='native-gate/native/AxoneManagedTraining/'+test+'/'
        value=window(gain,test);put(prefix+'feasibility.json',value['feasibility']);put(prefix+'probe0.json',value['probe']);files[prefix+'probe0.csv']=value['csv']
    return files,a.record(files['first-native-claim.json']),artifact


class ArchiveReading(unittest.TestCase):
    def setUp(self):self.files,self.claim,self.artifact=fixture()
    def read(self):return a.read_capture(self.files,expected_claim_record=self.claim,artifact=self.artifact)
    def edit(self,name,change):
        value=json.loads(self.files[name]);change(value);self.files[name]=encoded(value)
    def test_artifact_cannot_invent_individual_auxiliary_exits(self):
        self.artifact['individual_auxiliary_same_handle_exit_attested']=True
        with self.assertRaisesRegex(ValueError,'artifact_auxiliary_knowledge_changed'):self.read()
    def test_artifact_cannot_promote_original_build_owner(self):
        self.artifact['original_build_owner_complete']=True
        with self.assertRaisesRegex(ValueError,'artifact_auxiliary_knowledge_changed'):self.read()
    def test_runtime_cannot_change_unknown_auxiliary_exits(self):
        for name in ('cohort-foundations-admission-before.json','cohort-foundations-admission-after.json'):
            self.edit(name,lambda value:value.update(auxiliary_exit_times_status='captured'))
        with self.assertRaisesRegex(ValueError,'runtime_auxiliary_knowledge_changed'):self.read()
    def test_artifact_bytes_schema_cannot_replace_the_actual_gate_size_schema(self):
        for name in ('runtime-files-before.json','runtime-files-after.json'):
            self.files[name]=encoded(self.artifact['runtime_files'])
        with self.assertRaisesRegex(ValueError,'runtime_inventory_shape'):self.read()
    def test_synthetic_consistency_does_not_attest_real_execution_or_seal(self):
        value=self.read();self.assertEqual(value['samples_read'],4207);self.assertEqual(value['conditions'],7)
        for field in ('execution_attested','full_seal_verified','quantity_settlement_verified','training_attested','full_P8_accepted'):
            self.assertFalse(value[field])
    def test_claim_byte_changes_are_rejected(self):
        self.files['first-native-claim.json']+=b' '
        with self.assertRaisesRegex(ValueError,'claim_bytes'):self.read()
    def test_second_launch_or_training_claim_is_rejected(self):
        self.edit('first-native-claim.json',lambda d:d.update(automatic_native_retry_allowed=True))
        self.claim=a.record(self.files['first-native-claim.json'])
        with self.assertRaisesRegex(ValueError,'claim_semantics'):self.read()
    def test_foreign_capacity_ticket_is_rejected(self):
        self.edit('first-native-claim.json',lambda d:d['capacity_admission']['ticket'].update(root_commit='b'*40))
        self.claim=a.record(self.files['first-native-claim.json'])
        with self.assertRaisesRegex(ValueError,'claim_quantity'):self.read()
    def test_old_344_artifacts_cannot_support_new_seven(self):
        self.artifact['linked_required_inventory']=344
        with self.assertRaisesRegex(ValueError,'artifact_scope'):self.read()
    def test_incomplete_or_skipped_XML_is_rejected(self):
        self.files['native-gate/native.xml']=self.files['native-gate/native.xml'].replace(b'result="completed"',b'result="skipped"',1)
        with self.assertRaisesRegex(ValueError,'xml_completion'):self.read()
    def test_duplicate_XML_id_is_rejected(self):
        self.files['native-gate/native.xml']=self.files['native-gate/native.xml'].replace(a.TESTS[-1].split('.')[1].encode(),a.TESTS[0].split('.')[1].encode())
        self.files['native-gate/native.xml']=self.files['native-gate/native.xml'].replace(a.TESTS[-1].split('.')[0].encode(),a.TESTS[0].split('.')[0].encode())
        with self.assertRaisesRegex(ValueError,'xml_inventory'):self.read()
    def test_metadata_only_scope_cannot_stand_in_for_native_gate(self):
        self.edit('result.json',lambda d:d.update(kind='axone_cpp_metadata_native_gate'))
        with self.assertRaisesRegex(ValueError,'terminal_scope'):self.read()
    def test_an_active_or_forced_process_is_rejected(self):
        self.edit('native-gate/process/result.json',lambda d:d.update(descendants_terminated=True))
        with self.assertRaisesRegex(ValueError,'actual_process_closure'):self.read()
    def test_reused_process_identity_is_rejected(self):
        self.edit('native-gate/process/owned-process.json',lambda d:d.update(creation_filetime='134411352862719480'))
        with self.assertRaisesRegex(ValueError,'actual_process_identity'):self.read()
    def test_forged_capture_ack_is_rejected(self):
        self.edit('native-gate/process/capture-ack.json',lambda d:d.update(pid=124))
        with self.assertRaisesRegex(ValueError,'capture_handshake'):self.read()
    def test_larger_effective_job_limits_are_rejected(self):
        self.edit('native-gate/process/limits-after.json',lambda d:d.update(memory_bytes=a.MEMORY*2))
        with self.assertRaisesRegex(ValueError,'actual_job_limits'):self.read()
    def test_unhashed_runtime_semantic_edit_is_rejected(self):
        for name in ('runtime.json','native-gate/runtime.json'):
            self.edit(name,lambda d:d['build_flags'].update(another_flag=True))
        with self.assertRaisesRegex(ValueError,'runtime_identity_digest'):self.read()
    def test_changed_runtime_inventory_is_rejected(self):
        self.edit('runtime-files-after.json',lambda d:d.update(foreign=dict(bytes=1,sha256='1'*64)))
        with self.assertRaisesRegex(ValueError,'runtime_inventory'):self.read()
    def test_boundary_missing_executable_is_rejected(self):
        self.edit('native-gate/process/boundary-loaded-files.json',lambda d:d.pop(0))
        with self.assertRaisesRegex(ValueError,'boundary_modules_missing'):self.read()
    def test_a_shadowed_library_is_rejected(self):
        self.edit('native-gate/process/loaded-files.json',lambda d:d.append(dict(path='C:/Foreign/Qt5Core.dll',size=7,sha256='f'*64)))
        with self.assertRaisesRegex(ValueError,'shadow_project_library'):self.read()
    def test_subset_filter_is_rejected(self):
        self.edit('native-gate/process/request.json',lambda d:d['arguments'].__setitem__(0,'--gtest_filter='+a.TESTS[0]))
        with self.assertRaisesRegex(ValueError,'actual_unsplit_filter'):self.read()
    def test_omitted_gain_window_cannot_be_read_as_whole_series(self):
        del self.files['native-gate/native/AxoneManagedTraining/'+a.TESTS[-1].split('.')[1]+'/probe0.csv']
        with self.assertRaisesRegex(ValueError,'missing_member'):self.read()
    def test_completed_native_failure_is_retained_without_inventing_training(self):
        root=ET.fromstring(self.files['native-gate/native.xml']);root.set('failures','1')
        ET.SubElement(next(root.iter('testcase')),'failure',message='Synthetic retained harness diagnostic')
        self.files['native-gate/native.xml']=ET.tostring(root)
        inventory=a.junit(self.files['native-gate/native.xml'])
        gate=dict(kind='timelearner_native_test_gate_result',validity='valid',inventory=inventory,assertion_status='failed',execution='process_error')
        self.files['native-gate/result.json']=encoded(gate)
        self.edit('result.json',lambda d:d.update(gate=gate,native_checks_passed=False))
        self.edit('native-gate/process/result.json',lambda d:d.update(execution='process_error',returncode=1))
        value=self.read();self.assertEqual(len(value['native_harness_inventory']['failed_test_ids']),1)
        self.assertEqual(value['samples_read'],4207);self.assertFalse(value['training_attested'])
    def test_a_claim_dated_after_the_native_process_is_rejected(self):
        self.edit('first-native-claim.json',lambda d:d.update(created_utc_unix_ns=10**30))
        self.claim=a.record(self.files['first-native-claim.json'])
        with self.assertRaisesRegex(ValueError,'actual_process_identity'):self.read()
    def test_a_foreign_compiled_gitlink_is_rejected(self):
        for name in ('runtime.json','native-gate/runtime.json'):
            self.edit(name,lambda d:d['source_closure']['Libraries/Nmsdk-PulseLib'].update(head='b'*40))
        self.artifact['source_closure']['Libraries/Nmsdk-PulseLib']['head']='b'*40
        with self.assertRaisesRegex(ValueError,'compiled_gitlink'):self.read()
    def test_window_potential_labels_must_remain_model_units(self):
        name='native-gate/native/AxoneManagedTraining/'+a.TESTS[0].split('.')[1]+'/feasibility.json'
        self.edit(name,lambda d:d.update(potential_units='volts'))
        with self.assertRaises(ValueError):self.read()


if __name__=='__main__':unittest.main()
