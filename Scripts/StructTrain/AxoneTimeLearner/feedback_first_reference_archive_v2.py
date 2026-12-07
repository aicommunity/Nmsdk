"""Read retained first-reference7 evidence; a pure parser cannot attest execution."""
import copy
import hashlib
from pathlib import PureWindowsPath
import re
from xml.etree import ElementTree as ET
import feedback_first_reference_reading as numeric

ROOT='ae208e3474da72f928e032abf939c2508440160b'
BIN='29a37f35bf15a7e86b06d4fa17cdb9317772d552'
PULSE='a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4'
RDK='d59225a760d62de3ebb5843a0355e8130d6d0dc0'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
ATTEMPT='first-reference7-ae208e34-n15-01'
ATTEMPT_ROOT='E:/Nmsdk-AxoneTimeLearner-Data/NativeChecks/'+ATTEMPT
CASE='feedback_first_reference7_full'
RECIPE=dict(bytes=6538,sha256='1a36c3d332b2d5a455c6835af92aac6ab485601a59ef4a8c241668d2800bfef9')
GATE_SHA='01e4053a32ef9db21f42dc3fa8693423a9b9805040412f11ba9ff069c6348878'
HELPER_SHA='80c8639f5f97a0ec948673d72aad03b210fa8d5372ec2bb5b4857910055ecb2a'
TOOLS_ROOT='c21421f0c46e206d0c442114436d181c9b43bebe'
RECOVERY_PROOF=dict(bytes=4828,sha256='8793edc34a4fc3c5c3f974c291ef5509737af1303f70048b3e1d27a8909167dc')
RECOVERY_OWNER=dict(bytes=1254,sha256='9761d164c8c6f6f27aa2802a2e9941f1fcdc82d55b1247166dd1ac31937f68ba')
RECOVERY_STATUS=dict(original_build_owner_complete=False,
    individual_auxiliary_same_handle_exit_attested=False,auxiliary_exit_times_status='unknown',
    build_closure_recovery=[dict(path=r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\sdk333-closure340-01\verification.json',**RECOVERY_PROOF),
        dict(path=r'C:\Projects\nmsdk-axone-control\sdk333-closure340-owner-01\result.json',**RECOVERY_OWNER)])
WALL,MEMORY,PRIMARY=3600,4*1024**3,1024**3
TESTS=tuple('AxoneFeedbackGain'+code+'Check.'+name+'FirstReference' for code,name in (
    ('0000','Gain0'),('0005','Gain0p005'),('0020','Gain0p02'),('0050','Gain0p05'),
    ('0100','Gain0p1'),('0200','Gain0p2'),('0500','Gain0p5')))


def need(value,reason):
    if not value:raise ValueError('feedback_first_reference_archive_'+reason)


def record(raw):
    need(type(raw) is bytes,'raw_bytes')
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def path_key(path):
    return str(PureWindowsPath(path)).casefold()


def claim(value):
    need(value.get('kind')=='axone_first_reference7_first_native_claim' and value.get('schema_version')==1,'claim_kind')
    need(value.get('compiled_root_commit')==ROOT and value.get('execution_node')=='AQUA3060' and
        value.get('attempt_id')==ATTEMPT and value.get('expected_test_ids')==list(TESTS) and
        value.get('selected_test_id') is None,'claim_scope')
    need(value.get('original_recipe_record')==RECIPE and value.get('native_limits')==dict(
        maximum_wall_seconds=WALL,maximum_memory_bytes=MEMORY,maximum_primary_bytes=PRIMARY),'claim_inputs_or_limits')
    need(value.get('automatic_native_retry_allowed') is False and value.get('training_requested') is False and
        value.get('classification_requested') is False and value.get('potential_units')=='arbitrary_model_units','claim_semantics')
    need(type(value.get('created_utc_unix_ns')) is int and value['created_utc_unix_ns']>0 and
        type(value.get('producer_root_commit')) is str and re.fullmatch('[0-9a-f]{40}',value['producer_root_commit']),'claim_identity')
    admission=value['capacity_admission']
    need(admission['kind']=='axone_main_disk_admission' and admission['schema_version']==1 and
        admission['native_worker_lock_still_required'] is True,'claim_capacity_admission')
    ticket=admission['ticket']
    need(ticket['kind']=='axone_main_disk_reservation' and ticket['attempt_id']==ATTEMPT and ticket['case_id']==CASE and
        ticket['root_commit']==ROOT and ticket['storage_id']==ARCHIVE and ticket['volume_serial']=='CC129017' and
        ticket['reserved_bytes']==PRIMARY and ticket.get('purpose','native')=='native','claim_quantity')
    return value


def junit(raw):
    need(type(raw) is bytes and 0<len(raw)<=numeric.MAX_BYTES,'xml_budget')
    need(b'<!DOCTYPE' not in raw and b'<!ENTITY' not in raw,'xml_declaration')
    root=ET.fromstring(raw);cases=list(root.iter('testcase'))
    ids=[c.get('classname','')+'.'+c.get('name','') for c in cases]
    need(len(ids)==len(set(ids))==7 and set(ids)==set(TESTS),'xml_inventory')
    need(all(c.get('status')=='run' and c.get('result')=='completed' and c.find('skipped') is None for c in cases),'xml_completion')
    failed=[name for name,c in zip(ids,cases) if c.find('failure') is not None or c.find('error') is not None]
    need(root.get('tests')=='7' and root.get('disabled','0')=='0' and
        root.get('failures')==str(sum(c.find('failure') is not None for c in cases)) and
        root.get('errors')==str(sum(c.find('error') is not None for c in cases)),'xml_totals')
    return dict(expected=7,observed=7,failed_test_ids=failed,assertion_status='failed' if failed else 'passed',
        sha256=hashlib.sha256(raw).hexdigest())


def read_capture(files,*,expected_claim_record,artifact):
    """Validate byte inputs. The caller must separately verify the whole seal and ledger."""
    need(type(files) is dict and all(type(k) is str and type(v) is bytes and 0<len(v)<=numeric.MAX_BYTES for k,v in files.items()),'file_budget')
    used={}
    def raw(name):
        need(name in files,'missing_member:'+name);used[name]=record(files[name]);return files[name]
    def doc(name):return numeric.json_bytes(raw(name))
    need(record(raw('first-native-claim.json'))==expected_claim_record,'claim_bytes')
    first=claim(doc('first-native-claim.json'))
    need(artifact['kind']=='axone_first_reference7_closed_artifact_admission' and artifact['finished'] is True and
        artifact['complete'] is True and artifact['schema_version']==2 and
        artifact['compiled_root']==ROOT and artifact['linked_required_inventory']==351 and
        artifact['targeted_ids']==list(TESTS),'artifact_scope')
    need(artifact['original_build_owner_complete'] is False and
        artifact['individual_auxiliary_same_handle_exit_attested'] is False and
        all(artifact[key]==value for key,value in RECOVERY_STATUS.items()),'artifact_auxiliary_knowledge_changed')
    protocol_raw=raw('source-protocol.json');need(record(protocol_raw)==RECIPE,'recipe_bytes')
    protocol=numeric.json_bytes(protocol_raw)
    need(protocol['schema_version']==1 and protocol['protocol_id']=='P8-feedback-first-reference7-ae208e34-v2' and
        protocol['build_metadata_recovery']==dict(proof=RECOVERY_PROOF,owner=RECOVERY_OWNER,
            original_build_owner_complete=False,individual_auxiliary_same_handle_exit_attested=False,
            auxiliary_exit_times_status='unknown',compiler_or_inventory_retry_allowed=False),'recipe_recovery_policy')
    need(protocol['kind']=='axone_feedback_first_reference_runtime_contract' and protocol['compiled_root_commit']==ROOT and
        protocol['expected_test_ids']==list(TESTS) and protocol['gains']==list(numeric.GAINS) and
        protocol['maximum_wall_seconds']==WALL and protocol['maximum_memory_bytes']==MEMORY and
        protocol['maximum_expected_primary_bytes']==PRIMARY and protocol['potential_units']=='arbitrary_model_units','recipe_scope')
    terminal=doc('result.json');gate=doc('native-gate/result.json')
    need(terminal['kind']=='axone_server15_native_gate' and terminal['source_commit']==ROOT and terminal['archive_id']==ARCHIVE and
        terminal['partition']=='all' and terminal['selected_test_id'] is None and terminal['expected_cases']==7 and
        terminal['complete'] is True and terminal['gate']==gate,'terminal_scope')
    xml=junit(raw('native-gate/native.xml'))
    need(gate['kind']=='timelearner_native_test_gate_result' and gate['validity']=='valid' and gate['inventory']==xml and
        gate['assertion_status']==xml['assertion_status'],'gate_xml_agreement')
    success=not xml['failed_test_ids']
    need(type(terminal['native_checks_passed']) is bool and terminal['native_checks_passed']==success,'native_harness_status')
    spec=doc('gate-specification.json');need(spec==doc('native-gate/specification.json'),'specification_changed')
    need(spec['kind']=='timelearner_native_test_gate' and spec['schema_version']==7 and spec['expected_test_ids']==list(TESTS) and
        spec['maximum_wall_seconds']==WALL and spec['process_limits']==dict(memory_bytes=MEMORY,maximum_processes=8) and
        spec['cooperative_runtime_capture'] is True and spec['asan_options']=='' and spec['artifact_directories']=={},'actual_native_specification')
    need(path_key(spec['source_root'])==path_key('C:/Projects/nmsdk-axone-sdks/ae208e34') and
        path_key(spec['runtime_manifest'])==path_key(ATTEMPT_ROOT+'/runtime.json') and
        path_key(spec['worker_lock'])==path_key('E:/Nmsdk-AxoneTimeLearner-Data/Locks/native-worker.lock'),'actual_specification_paths')
    process=doc('native-gate/process/result.json');owned=doc('native-gate/process/owned-process.json')
    need(process['kind']=='timelearner_windows_process_result' and process['validity']=='valid' and
        process['all_processes_closed'] is True and process['descendants_terminated'] is False and
        process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed','actual_process_closure')
    need((process['execution'],process['returncode'])==(('completed',0) if success else ('process_error',1)) and
        gate['execution']==process['execution'],'process_xml_exit')
    ft=owned['creation_filetime'];times=process['process_times']
    need(type(owned['pid']) is int and owned['pid']>0 and owned['suspended_until_limits_applied'] is True and
        type(ft) is str and ft.isdigit() and times['creation_filetime']==ft and
        int(times['exit_filetime'])>=int(ft)>116444736000000000 and
        first['created_utc_unix_ns']<(int(ft)-116444736000000000)*100,'actual_process_identity')
    ready=doc('native-gate/process/capture-ready.json');ack=doc('native-gate/process/capture-ack.json')
    identity=dict(schema_version=2,pid=owned['pid'],creation_filetime=ft)
    need(ready==dict(identity,kind='native_runtime_capture_ready') and ack==dict(identity,kind='native_runtime_capture_ack'),'capture_handshake')
    limits=doc('native-gate/process/limits-before-exec.json');after=doc('native-gate/process/limits-after.json')
    for value in (limits,after):
        need(value['flags']==0x2208 and value['memory_bytes']==MEMORY and value['maximum_processes']==8,'actual_job_limits')
    runtime=doc('runtime.json');need(runtime['schema_version']==2 and runtime==doc('native-gate/runtime.json'),'runtime_manifest_changed')
    from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json
    need(runtime['runtime_identity']==runtime_content_identity(runtime) and
        runtime['runtime_fingerprint']==digest_json(runtime['runtime_identity']),'runtime_identity_digest')
    closure=runtime['source_closure']
    need(closure==artifact['source_closure'] and closure['root']==dict(head=ROOT,status=''),'compiled_source_closure')
    for name,commit in (('Bin',BIN),('Libraries/Nmsdk-PulseLib',PULSE),('Rdk',RDK)):
        need(closure[name]==dict(recorded_gitlink=commit,head=commit,status=''),'compiled_gitlink')
    need(all(row['status']=='' for row in closure.values()),'dirty_compiled_source')
    need(runtime['runtime_fingerprint']==terminal['runtime_fingerprint']==owned['runtime_fingerprint'],'runtime_fingerprint')
    compiler=doc('resolved-compiler.json')
    need(compiler['compiler']==runtime['compiler'] and
        {k:compiler['cache'][k] for k in ('path','sha256')}=={k:artifact['cache'][k] for k in ('path','sha256')} and
        compiler['cache']['size']==artifact['cache']['bytes'],'compiler_cache_identity')
    flags=runtime['build_flags']
    need(flags['axon_supervisor_sha256']==GATE_SHA and flags['axon_cohort_verifier_sha256']==HELPER_SHA and
        flags['axon_cohort_tools_commit']==TOOLS_ROOT,'actual_gate_and_helper')
    raw_before=doc('runtime-files-before.json')
    need(raw_before==doc('runtime-files-after.json') and type(raw_before) is dict and
        all(type(row) is dict and set(row)=={'size','sha256'} and type(row['size']) is int and row['size']>=0
            for row in raw_before.values()),'runtime_inventory_shape')
    before={name:dict(bytes=row['size'],sha256=row['sha256']) for name,row in raw_before.items()}
    need(before==artifact['runtime_files'],'runtime_inventory')
    admission=doc('cohort-foundations-admission-before.json')
    need(admission==doc('cohort-foundations-admission-after.json') and admission['scope']=='seven_physical_first_references_only' and
        admission['compiled_root_commit']==ROOT and admission['runtime_files']==before and
        admission['source_closure']==closure and admission['full_P8_accepted'] is False,'runtime_admission_changed')
    need(admission['original_build_owner_complete'] is False and
        admission['individual_auxiliary_same_handle_exit_attested'] is False and
        all(admission[key]==value for key,value in RECOVERY_STATUS.items()),'runtime_auxiliary_knowledge_changed')
    executable=runtime['executable'];origin=PureWindowsPath(executable['path']).parent
    need(path_key(owned['executable'])==path_key(executable['path']),'actual_executable_path')
    project={}
    for value in [executable,runtime['app_ini'],*runtime['resolved_libraries']]:
        relative=PureWindowsPath(value['path']).relative_to(origin).as_posix()
        need(relative in before and before[relative]==dict(bytes=value['size'],sha256=value['sha256']),'runtime_file_identity')
        project[path_key(value['path'])]=value
    loaded=doc('native-gate/process/loaded-files.json');boundary=doc('native-gate/process/boundary-loaded-files.json')
    def indexed(rows):
        need(type(rows) is list and rows and len(rows)<=4096,'module_count')
        result={path_key(row['path']):row for row in rows};need(len(result)==len(rows),'duplicate_module')
        return result
    loaded,boundary=indexed(loaded),indexed(boundary)
    need(path_key(executable['path']) in boundary and all(loaded.get(k)==v for k,v in boundary.items()),'boundary_modules_missing')
    for key,value in loaded.items():
        if key in project:need(value==project[key],'loaded_project_file_changed')
        else:need(PureWindowsPath(value['path']).name.casefold() not in
            {PureWindowsPath(v['path']).name.casefold() for v in project.values()},'shadow_project_library')
    request=doc('native-gate/process/request.json')
    need(request['runtime']==runtime and request['memory_bytes']==MEMORY and request['maximum_processes']==8 and
        request['maximum_wall_seconds']==WALL and request['job_name']==owned['job_name'],'actual_process_request')
    args=request['arguments'];need(len(args)==4 and args[0]=='--gtest_filter='+':'.join(TESTS) and
        args[1].startswith('--gtest_output=xml:') and args[2]=='--timelearner-capture-directory','actual_unsplit_filter')
    need(path_key(args[1][len('--gtest_output=xml:'):])==path_key(ATTEMPT_ROOT+'/native-gate/native.xml') and
        path_key(args[3])==path_key(ATTEMPT_ROOT+'/native-gate/process') and
        path_key(request['working_directory'])==path_key(origin),'actual_process_paths')
    cases=[]
    for test_id,gain in zip(TESTS,numeric.GAINS):
        prefix='native-gate/native/AxoneManagedTraining/'+test_id.split('.',1)[1]+'/'
        cases.append(dict(test_id=test_id,gain=gain,feasibility=doc(prefix+'feasibility.json'),
            probe=doc(prefix+'probe0.json'),csv=raw(prefix+'probe0.csv')))
    result=numeric.read_grid(TESTS,cases)
    result.update(kind='axone_feedback_first_reference_capture_reading',native_harness_inventory=xml,
        primary_evidence_consistent=True,execution_attested=False,full_seal_verified=False,
        quantity_settlement_verified=False,claim_record=copy.deepcopy(expected_claim_record),inputs=used)
    return result
