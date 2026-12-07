"""Bind seven first-reference observations to the separate, closed SDK333 build."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import subprocess

KIND = 'axone_feedback_first_reference_runtime_contract'
ROOT = 'ae208e3474da72f928e032abf939c2508440160b'
BIN = '29a37f35bf15a7e86b06d4fa17cdb9317772d552'
PULSE = 'a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4'
RDK = 'd59225a760d62de3ebb5843a0355e8130d6d0dc0'
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
TOOLS = (SCRIPTS+'Run-Server15NativeGate.py', SCRIPTS+'feedback_first_reference_runtime_contract.py')
PREFIX = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SOURCE_NAME = PREFIX+'P8/feedback-first-reference-gain-v1/protocol.json'
FULL_NAME = PREFIX+'protocols/P8-feedback-first-reference-full-sdk-v1.json'
BUILD_NAME = 'ae208e34-axone-feedback-reference-release-01'
PROJECTION_NAME = 'ae208e34-first-reference7-projection-02'
RECOVERY_PROOF_RECORD = dict(bytes=4828,sha256='8793edc34a4fc3c5c3f974c291ef5509737af1303f70048b3e1d27a8909167dc')
RECOVERY_OWNER_RECORD = dict(bytes=1254,sha256='9761d164c8c6f6f27aa2802a2e9941f1fcdc82d55b1247166dd1ac31937f68ba')
GAINS = (0, .005, .02, .05, .1, .2, .5)
WALL, MEMORY, PRIMARY = 3600, 4*1024**3, 1024**3
SOURCES = (
    'Tests/Integration/Libraries/CMakeLists.txt',
    'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp',
    'Tests/Integration/Support/AxoneFeedbackFeasibilityChecks.inc',
    'Tests/Integration/Support/AxoneBankFeedbackControl.h',
    *('Libraries/Nmsdk-PulseLib/Core/'+name for name in (
        'NNeuronAxoneTimeLearner.h', 'NNeuronAxoneTimeLearner.cpp',
        'NAxoneTreeChain.h', 'NAxoneTreeChain.cpp',
        'TimeLearner/AxoneManagedTraining.h', 'TimeLearner/AxoneManagedTraining.cpp',
        'TimeLearner/NativeProbe.cpp', 'TimeLearner/AxoneNativeProbe.cpp', 'TimeLearner/StorageProfiles.cpp')),
    SOURCE_NAME, FULL_NAME,
)


def need(condition, reason):
    if not condition:
        raise ValueError('feedback_first_reference7_'+reason)


def read(path):
    path = Path(path)
    need(0 < path.stat().st_size <= 1024**2, 'metadata_size')
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate_json_key')
            result[key] = value
        return result
    def nonfinite(value):
        raise ValueError('feedback_first_reference7_nonfinite_json')
    return json.loads(path.read_bytes(), object_pairs_hook=pairs, parse_constant=nonfinite)


def raw_record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def record(path):
    return dict(path=str(path), **raw_record(path))


def source_record(source, name):
    raw = (Path(source)/name).read_bytes()
    need(b'\0' not in raw, 'nontext_source')
    raw.decode('utf-8-sig')
    raw = raw.replace(b'\r\n', b'\n')
    return dict(workspace_path=name, canonical_lf_bytes=len(raw), canonical_lf_sha256=hashlib.sha256(raw).hexdigest())


def git(repo, *args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        '-C', str(repo), *args], creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
        job['all_processes_closed'] and not job['descendants_terminated'])


def contract(source, tools):
    source = Path(source)
    need(type(tools) is dict and set(tools)=={'root_commit', 'records'}, 'tools_shape')
    need(type(tools['root_commit']) is str and re.fullmatch('[0-9a-f]{40}', tools['root_commit']), 'tools_commit')
    need(type(tools['records']) is list and [row.get('workspace_path') for row in tools['records']]==list(TOOLS), 'tools_inventory')
    for row in tools['records']:
        need(set(row)=={'workspace_path','canonical_lf_bytes','canonical_lf_sha256'} and
            type(row['canonical_lf_bytes']) is int and row['canonical_lf_bytes']>0 and
            type(row['canonical_lf_sha256']) is str and re.fullmatch('[0-9a-f]{64}',row['canonical_lf_sha256']), 'tools_record')
    for name in (SOURCE_NAME, FULL_NAME):
        published = git(CACHE/'Bin', 'show', BIN+':'+name[4:])
        need((source/name).read_bytes().replace(b'\r\n',b'\n')==published.replace(b'\r\n',b'\n'), 'source_configuration_changed')
    config, full = read(source/SOURCE_NAME), read(source/FULL_NAME)
    need(config['gains']==list(GAINS) and config['source_M']==2 and config['frequency_hz']==2000 and
        config['end_tick']==600 and config['samples_per_window']==601 and config['receiver_threshold']==.0035 and
        config['potential_units']=='arbitrary_model_units' and not config['calibrated_SI_potential_scale'] and
        config['whole_packet_on_every_branch'] and not config['pulse_router_used'] and
        config['first_presentation']==dict(purpose='CapturingReferences',input_index=0,
            maximum_actual_presentations=1,full_training=False,bank_writes=False,delay_writes=False) and
        not config['runtime_execution_allowed'], 'compiled_source_configuration')
    need(full['accepted_pulse']==PULSE and full['accepted_CPP_namespace_files']==619 and
        full['required_linked_inventory_count']==351 and full['targeted_gain_count']==7, 'full_build_profile')
    text = (source/'Tests/Integration/Support/AxoneFeedbackFeasibilityChecks.inc').read_text(encoding='utf-8')
    actual = [a+'.'+b for a,b in re.findall(r'TEST_F\((\w+),\s*(\w+)\)',text)]
    selected = config['expected_test_ids']
    need(len(selected)==len(set(selected))==7 and actual==selected, 'actual_test_inventory')
    need('#include "../Support/AxoneFeedbackFeasibilityChecks.inc"' in
        (source/'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp').read_text(encoding='utf-8'), 'translation_unit_include')
    return dict(kind=KIND,schema_version=1,protocol_id='P8-feedback-first-reference7-ae208e34-v2',
        runtime_execution_allowed=True,compiled_root_commit=ROOT,metadata_tools=tools,
        build_metadata_recovery=dict(proof=RECOVERY_PROOF_RECORD,owner=RECOVERY_OWNER_RECORD,
            original_build_owner_complete=False,individual_auxiliary_same_handle_exit_attested=False,
            auxiliary_exit_times_status='unknown',compiler_or_inventory_retry_allowed=False),
        test_target='Test_PulseLib_StorageComponents',expected_test_ids=selected,
        source_records=[source_record(source,name) for name in SOURCES],
        maximum_wall_seconds=WALL,maximum_memory_bytes=MEMORY,maximum_expected_primary_bytes=PRIMARY,
        potential_units='arbitrary_model_units',calibrated_SI_potential_scale=False,
        gains=list(GAINS),source_M=2,frequency_hz=2000,samples_per_condition=601,
        ordinary_pulse_source=True,whole_packet_on_every_branch=True,pulse_router_used=False,
        first_reference_only=True,maximum_presentations_per_condition=1,
        wave_assignment='OrderedWholeBurst',peak_selection='AssignedBurstWave',
        negative_native_wave_verdict_is_retained=True,all_seven_before_profile_selection=True,
        full_training_executed=False,bank_writes=False,delay_writes=False,
        old_native13_repeated=False,old_native216_repeated=False,
        artifact_admission_required=True,independent_sealed_numeric_reading_required=True,
        automatic_profile_selection=False,main_M4_scientific_matrix=False,
        classification_attested=False,independent_Cal_Test_required=True,full_P8_completed=False)


def validate(value, source):
    need(type(value) is dict and value==contract(source,value.get('metadata_tools')), 'recipe_changed')


def admit_source(value, source, producer):
    source = Path(source)
    need(git(source,'rev-parse','HEAD').decode().strip()==ROOT, 'compiled_source')
    for path,commit in (('Bin',BIN),('Libraries/Nmsdk-PulseLib',PULSE),('Rdk',RDK)):
        need(git(source,'rev-parse','HEAD:'+path).decode().strip()==commit and
            git(source/path,'rev-parse','HEAD').decode().strip()==commit, 'compiled_gitlink')
    validate(value,source)
    paths = (Path(producer),Path(producer).with_name('feedback_first_reference_runtime_contract.py'))
    for row,path in zip(value['metadata_tools']['records'],paths):
        need(source_record(path.parent,path.name)==dict(row,workspace_path=path.name), 'metadata_tool_changed')
        need(git(CACHE,'show',value['metadata_tools']['root_commit']+':'+row['workspace_path']).replace(b'\r\n',b'\n')==
            path.read_bytes().replace(b'\r\n',b'\n'), 'metadata_tool_not_published')
    return dict(compiled_root_commit=ROOT,metadata_tools=value['metadata_tools'],gate_producer=record(paths[0]),
        contract_helper=record(paths[1]),original_compiled_SDK_not_modified=True)


def inventory(root):
    result = {}
    for path in sorted(Path(root).rglob('*')):
        need(not path.is_symlink() and not path.is_junction(), 'runtime_reparse')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = raw_record(path)
    return result


def semantic_flags(admission):
    return dict(axon_cohort_verifier_sha256=admission['contract_helper']['sha256'],
        axon_cohort_tools_commit=admission['metadata_tools']['root_commit'])


def required_inventory(source):
    source = Path(source)
    full = read(source/FULL_NAME)
    inputs = full['inventory_sources']
    def doc(key):
        return read(source/'Bin'/inputs[key])
    suite = 'AxoneArborInterleavedTrainingCheck.'
    old = set(doc('retained296')['expected_test_ids'])
    old |= {row['native_test_id'] for row in doc('bank_controls12')['conditions']}
    old |= {suite+name for name in doc('startup')['new_native_tests']}
    recognition = doc('recognition')
    capture = {'AxoneArborRecognitionCaptureCheck.'+name for name in recognition['fixed_M2_fixture_names']}
    capture |= {recognition['parameter_M4_suite']+'.'+recognition['parameter_M4_test']+
        f'/span{span}_{mode}_r2_relative' for span in (25,50,100,200,480) for mode in ('ns','rs')}
    base = old|capture|{suite+name for name in doc('readiness')['new_fixture_names']}
    selected = doc('feedback_first_reference')['expected_test_ids']
    need(len(old)==306 and len(capture)==34 and len(base)==344 and len(selected)==len(set(selected))==7 and
        not base&set(selected), 'required_inventory_sources')
    return base|set(selected), selected


def validate_recovery340_documents(proof, owner):
    need(proof['kind']=='axone_sdk333_postclosure_compilation_audit340' and
        proof['finished'] is True and proof['complete'] is True and
        proof['producer_root']=='5d967b320e5753964c29722e30ac49938d884856' and
        proof['models_executed'] is False and proof['compiler_repeated'] is False and
        proof['inventory_command_repeated'] is False and proof['original_owner_promoted'] is False and
        proof['runtime_artifact_admission_complete'] is False and proof['first_native7_started'] is False and
        proof['all_nine_source_closures_unchanged'] is True and
        proof['source_tests']==dict(tests_run=16,failures=0,errors=0,skipped=0), 'recovery340_scope')
    expected=dict(compile_link_deploy_attested=True,whole_build_job_naturally_closed=True,
        original_owner_complete=False,original_auxiliary_observer_complete=False,
        individual_auxiliary_same_handle_exit_attested=False,auxiliary_exit_times_status='unknown',
        auxiliary_memberships_observed=491,required_linked_ids=351,targeted_gain_conditions=7,
        models_executed=False,scientific_execution_attested=False,runtime_artifact_admission_complete=False)
    need(proof['actual_closed_build']==expected, 'recovery340_knowledge_changed')
    need(owner['kind']=='axone_sdk333_postclosure_audit340_owner' and owner['finished'] is True and
        owner['complete'] is True and owner['models_executed'] is False and natural(owner['owned_job']), 'recovery340_owner')
    job=owner['owned_job']
    need(job['job_name']==r'Local\AxoneWorker-a1c2a18f-e2a9-48a3-ad37-51bdb7fc6669' and
        job['process_times']['creation_filetime']=='134411429917113007' and
        job['process_times']['exit_filetime']=='134411433500108298', 'recovery340_identity')
    closure=proof['compiled_source_closure']
    need(closure['root']==dict(head=ROOT,status='') and all(row['status']=='' for row in closure.values()) and
        all(closure[name]==dict(recorded_gitlink=commit,head=commit,status='') for name,commit in
            (('Bin',BIN),('Libraries/Nmsdk-PulseLib',PULSE),('Rdk',RDK))), 'recovery340_source')


def recovered_build340(source, data, cache, original_owner, controller, observer, job):
    proof_path=Path(data)/'Reviews/sdk333-closure340-01/verification.json'
    owner_path=CONTROL/'sdk333-closure340-owner-01/result.json'
    need(raw_record(proof_path)==RECOVERY_PROOF_RECORD and raw_record(owner_path)==RECOVERY_OWNER_RECORD,
         'recovery340_bytes_changed')
    proof,owner=read(proof_path),read(owner_path)
    validate_recovery340_documents(proof,owner)
    need(owner['verification']==record(proof_path) and proof['compiled_source_closure']==controller['source_before'],
         'recovery340_binding')
    need(Path(cache).resolve()==(Path(r'C:\Projects\nmsdk-axone-builds')/BUILD_NAME/'CMakeCache.txt').resolve() and
        record(cache)==proof['cache'], 'recovery340_cache_changed')
    evidence=proof['original_evidence']
    need(set(evidence)=={'owner','controller','observer','job','identity','request','built','inventory'}, 'recovery340_evidence_inventory')
    for row in evidence.values():
        need(raw_record(row['path'])=={key:row[key] for key in ('bytes','sha256')}, 'recovery340_original_changed')
    need(raw_record(CONTROL/'feedback-sdk333-owner-01/result.json')==
        {key:evidence['owner'][key] for key in ('bytes','sha256')} and
        raw_record(CONTROL/'feedback-sdk333-owner-01/auxiliary-observer.json')==
        {key:evidence['observer'][key] for key in ('bytes','sha256')}, 'recovery340_original_paths')
    need(original_owner['finished'] is True and original_owner['complete'] is False and
        original_owner['build_owned_job']==job and original_owner['build_result']==controller and
        original_owner['auxiliary_observer']==observer and observer['finished'] is True and
        observer['complete'] is False and observer['strict_membership_requeries']==0 and
        len(observer['auxiliaries'])==491 and
        'native_evidence.EvidenceError: incomplete_windows_job_membership' in observer['error'], 'recovery340_original_failure')
    return [proof_path,owner_path]


def completed_build(source, *, data, cache):
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    source,data = Path(source),Path(data)
    base = CONTROL/'feedback-sdk333-owner-01'
    review = data/'Reviews/feedback-sdk333-build-01'
    owner_path,controller_path = base/'result.json',base/'build-controller/result.json'
    owner,controller = read(owner_path),read(controller_path)
    job,identity,request = (read(review/name) for name in ('result.json','owned-process.json','request.json'))
    need(owner['finished'] and (owner['complete'] or
        (owner.get('complete') is False and owner.get('error','').rstrip().endswith('AssertionError'))) and
        controller['finished'] and controller['complete'] and
        controller['full_sdk_compiled'] and controller['compiled_root']==ROOT and
        controller['required_linked_inventory']==351 and controller['targeted_native_count']==7 and
        controller['all_eight_reference_sources_unchanged'], 'build_not_finished')
    need(owner['build_owned_job']==job and natural(job), 'build_job_not_naturally_closed')
    need(identity['pid']==13540 and identity['creation_filetime']==job['process_times']['creation_filetime']==
        '134411301137252036', 'build_identity')
    need(request['memory_bytes']==8*1024**3 and request['maximum_processes']==64 and
        request['maximum_wall_seconds']==21600 and request['arguments']==['--build'], 'build_limits')
    declaration_path = CONTROL/'feedback-sdk333-source-01/source.json'
    declaration = read(declaration_path)
    entry = CONTROL/'prepare-build-feedback-sdk-333.py'
    need(declaration['compiled_root']==ROOT and raw_record(entry)==declaration['entry_record'] and
        request['entry']==file_record(entry), 'build_entry')
    need(git(CACHE,'show',ROOT+':'+declaration['workspace_path'])==entry.read_bytes(), 'build_entry_not_published')
    observer_path = base/'auxiliary-observer.json'
    observer = read(observer_path)
    need(observer==owner['auxiliary_observer'] and observer['finished'], 'auxiliary_observer_not_closed')
    recovery=[]
    if owner['complete']:
        need(observer['complete'], 'auxiliary_observer_not_closed')
    else:
        recovery=recovered_build340(source,data,cache,owner,controller,observer,job)
    syntax_owner_path = CONTROL/'feedback329-owner-01/result.json'
    syntax_path = data/'Reviews/feedback329-source-01/verification.json'
    need(raw_record(syntax_path)==dict(bytes=49582,sha256='6ce7a7b8cba3dab9d9b7d547efed2fb436a2ae870dddbb27629f3e1bdd64c52e') and
        raw_record(syntax_owner_path)==dict(bytes=1214,sha256='3da47db74207567f9efec1384202e831350dbe30527f7072dc7a45a45e6116c2'), 'accepted_syntax_changed')
    syntax_owner,syntax = read(syntax_owner_path),read(syntax_path)
    need(syntax_owner['finished'] and syntax_owner['complete'] and natural(syntax_owner['owned_job']) and
        syntax['complete'] and syntax['syntax']['returncode']==0 and syntax['declared_conditions']==7, 'syntax_not_accepted')
    build_path = data/'Builds/build-axone-feedback-reference-ae208e34-01/build-result.json'
    built,full = read(build_path),read(source/FULL_NAME)
    need(built['completed'] and built['error'] is None and
        all(built[key]==0 for key in ('configure_exit','build_exit','deployment_exit')), 'actual_build_profile_failed')
    need([row['target'] for row in built['preflight_exits']]==full['preflight_targets'] and
        all(row['exit_code']==0 for row in built['preflight_exits']), 'actual_object_preflights')
    need(source_closure(source)==controller['source_before'], 'compiled_source_changed')
    stdout = base/'build-controller/native-inventory.stdout.log'
    need(0 < stdout.stat().st_size <= 2*1024**2, 'inventory_size')
    ids,suite = set(),None
    for line in stdout.read_text().splitlines():
        if line and not line.startswith(' ') and line.split('#',1)[0].strip().endswith('.'):
            suite = line.split('#',1)[0].strip()[:-1]
        elif suite and line.startswith('  ') and line.strip():
            test_id = suite+'.'+line.strip().split()[0]
            need(test_id not in ids, 'duplicate_linked_test')
            ids.add(test_id)
    required,selected = required_inventory(source)
    need(len(required)==351 and required<=ids and controller['targeted_native_test_ids']==sorted(selected), 'actual_full_inventory')
    evidence = [owner_path,controller_path,observer_path,declaration_path,entry,build_path,stdout,
        syntax_owner_path,syntax_path,review/'result.json',review/'owned-process.json',review/'request.json',*recovery]
    return dict(compiled_root=ROOT,linked_required_inventory=351,targeted_ids=selected,
        source_closure=controller['source_before'],cache=record(cache),evidence=[record(path) for path in evidence],
        build_closure_recovery=[record(path) for path in recovery],
        original_build_owner_complete=owner['complete'],
        individual_auxiliary_same_handle_exit_attested=observer['complete'],
        auxiliary_exit_times_status='unknown' if recovery else 'captured')


def admit_runtime(value, source, producer, *, data, runtime, cache, wall_seconds, memory_bytes, partition, case_id):
    need(wall_seconds==WALL and memory_bytes==MEMORY and partition=='all' and case_id is None, 'limits_changed')
    result = admit_source(value,source,producer)
    proof_path = Path(data)/'Reviews/first-reference344-artifacts-01/verification.json'
    owner_path = CONTROL/'first-reference344-artifacts-owner-01/result.json'
    proof,owner = read(proof_path),read(owner_path)
    need(owner['finished'] and owner['complete'] and natural(owner['owned_job']) and
        owner['verification']==record(proof_path), 'artifact_owner_not_accepted')
    need(proof['kind']=='axone_first_reference7_closed_artifact_admission' and proof['finished'] and proof['complete'] and
        proof.get('schema_version')==2 and
        proof['compiled_root']==ROOT and proof['linked_required_inventory']==351 and
        proof['targeted_ids']==value['expected_test_ids'], 'closed_artifacts_not_admitted')
    need(Path(runtime).resolve()==(Path(data)/'Runtime'/PROJECTION_NAME).resolve() and
        inventory(runtime)==proof['runtime_files'], 'runtime_projection_changed')
    need(Path(cache).resolve()==(Path(r'C:\Projects\nmsdk-axone-builds')/BUILD_NAME/'CMakeCache.txt').resolve() and
        raw_record(cache)=={key:proof['cache'][key] for key in ('bytes','sha256')}, 'cache_changed')
    for row in proof['evidence']:
        need(raw_record(row['path'])=={key:row[key] for key in ('bytes','sha256')}, 'closed_evidence_changed')
    # Re-admit the actual complete build; an artifact's boolean cannot replace it.
    built = completed_build(source,data=data,cache=cache)
    need(len(built['build_closure_recovery'])==2 and built['original_build_owner_complete'] is False and
        built['individual_auxiliary_same_handle_exit_attested'] is False and built['auxiliary_exit_times_status']=='unknown',
        'v2_recovery_policy')
    need(all(proof[key]==built[key] for key in ('compiled_root','linked_required_inventory','targeted_ids','source_closure','cache','evidence',
        'build_closure_recovery','original_build_owner_complete','individual_auxiliary_same_handle_exit_attested','auxiliary_exit_times_status')),
        'artifact_build_identity_changed')
    result.update(scope='seven_physical_first_references_only',full_P8_accepted=False,
        source_closure=proof['source_closure'],artifact_admission=record(proof_path),artifact_owner=record(owner_path),
        runtime_files=proof['runtime_files'],cache=record(cache),build_closure_recovery=proof['build_closure_recovery'],
        original_build_owner_complete=False,individual_auxiliary_same_handle_exit_attested=False,auxiliary_exit_times_status='unknown')
    return result
