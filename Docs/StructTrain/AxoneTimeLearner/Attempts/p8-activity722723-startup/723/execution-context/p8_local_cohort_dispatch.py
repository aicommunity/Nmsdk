"""Execute only the ten centrally admitted597 cases through owned nested Jobs.

No retries or new capacity tickets. Every scientific child owns its Native,
first claim, input copies and primary directory. The cohort has one aggregate
kernel budget and may cancel only its retained children. Old525/589 lanes are
observed by exact identity, never changed. Qualification never creates claims.
"""
import copy
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sys
import time
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
GIB,MIB=1024**3,1024**2
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1/'
PLACE={25:'AQUA3060',50:'MINIPC',100:'MINIPC',200:'AQUA3060',480:'MINIPC'}
NATIVE=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000)
CHILD=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800)
PRIMARY=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)
PROOF=dict(bytes=3475,sha256='863705b887bfe21f290de9fc0bdb49462bba1d33ae70ed6b3ec11a841edbab30')
OWNER=dict(bytes=810,sha256='cfd3ccb7a32a79aa55d773dba67efe30a55508e1b9f70c156e4749881f7b4c32')


def need(value,reason):
    if not value:raise ValueError('p8_local_cohort_'+reason)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def context(own,stage,node,mode):
    own=Path(own);sys.path.insert(0,str(own))
    support=load('P8_cohort_support_'+str(os.getpid()),own/'p8_peer_control_support.py')
    descriptor=support.read(own/'source.json');p=support.read(own/'protocol.json')
    expected_spans=[25,50,100,200,480] if mode=='qualify' else [k for k,v in PLACE.items() if v==node]
    need(p['kind']=='axone_P8_local_cohort_dispatch' and p['schema_version']==1 and p['stage']==stage and
        p['node']==node and p['mode']==mode and p['spans_ms']==expected_spans and
        p['native_limits']==NATIVE and p['case_owner_limits']==CHILD and p['primary_limits']==PRIMARY and
        p['minimum_start_available_bytes']==16*GIB and p['minimum_run_available_bytes']==2*GIB and
        p['aggregate_primary_bytes']==(12 if node=='AQUA3060' else 18)*GIB and
        p['minimum_disk_free_bytes']==64*GIB and p['old_scientific_output_headroom_bytes']==6*GIB and
        p['maximum_parallel']==(10 if mode=='qualify' else len(expected_spans)*2) and
        p['limits']==(dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) if mode=='qualify' else
            dict(memory_bytes=12*GIB,maximum_processes=64,maximum_wall_seconds=120600)) and
        p['Native_allowed'] is (mode=='dispatch') and p['automatic_retry_allowed'] is False and
        p['new_tickets_allowed'] is p['independent_Test_allowed'] is p['full_P8_accepted'] is False,
        'exact_finite_published_policy')
    need((mode=='qualify' and p['qualification'] is None) or
        (mode=='dispatch' and type(p['qualification']) is dict),'explicit_qualification_binding')
    ctx=support.PeerControl(stage,Path(descriptor['entry_record']['path']),p,source_files=12)
    need(own==ctx.own,'own_source_directory')
    return ctx,support,p


def shared(support,node):
    failures=[]
    for candidate in ([str(D)] if node=='AQUA3060' else [r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data']):
        root=Path(candidate)
        try:
            need(support.record(root/'archive.root.json')==dict(bytes=417,
                sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'identified_15E_marker')
            return root
        except Exception as error:failures.append(dict(path=candidate,error=repr(error)))
    raise ValueError('p8_local_cohort_shared_15E_unavailable '+repr(failures))


def mapped(root,path):
    path=Path(path);need(path.is_absolute() and path.is_relative_to(D),'declared_15E_reference_only')
    return root/path.relative_to(D)


def semantics(a,value,span,method,*,claim_exists=False):
    case=f'p8s_span{span}_r01_same_o7_hetero_{method}_seq'
    need(not claim_exists,'physical_claim_already_consumed')
    need(a['complete'] is True and a['execution_node']==PLACE[span] and a['case_id']==case and
        a['span_ms']==span and a['method']==method and a['native_ID']==ID and a['scientific_runtime_fingerprint']==FP and
        a['native_limits']==NATIVE and a['outer_limits']==CHILD and a['primary_limits']==PRIMARY and
        a['first_claim_consumed'] is a['independent_Test_admitted'] is a['automatic_retry_allowed'] is False,
        'case_specific_admission')
    key=a['physical_execution_sha256']
    need(re.fullmatch('[0-9a-f]{64}',key) and key!='805326341f0c6ef0c94a86bfff36ca574b2ce33b49b076aa83c1d05e2debf0d9' and
        Path(a['first_claim'])==D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json','new_hetero_physical_identity')
    need(value['kind']=='axone_p8_private_train_cal_case' and value['id']==value['native_case_id']==case and
        value['native_attempt_id']==a['attempt_id'] and value['planned_physical_execution_sha256']==key and
        value['runtime_execution_allowed'] is True and value['independent_Test_available_to_training'] is False and
        value['repaired_runtime_fingerprint']==FP and value['schedule']=='complete_sessions' and
        value['factors']==dict(span_ms=span,receiver_count=1,target_policy='same_historical_target',target_offset=7,initial='hetero',method=method),
        'unchanged_prespecified_physics_and_scope')
    b=value['training_binding'];targets=b['receiver_targets']
    need(b['method']==method and len(targets)==1 and targets[0]['target_sample_id']=='matrix_7' and
        targets[0]['local_feedback_enabled'] is targets[0]['teacher_enabled'] is True and
        targets[0]['plasticity_enabled'] is method.endswith('_plastic') and
        targets[0]['maximum_presentations']==128 and targets[0]['learning_presentations']==120,'actual_local_training_mode')
    admission=a['central_capacity_admission'];ticket=admission['ticket']
    need(value['actual_resource_ticket']==admission and ticket['attempt_id']==a['attempt_id'] and ticket['case_id']==case and
        ticket['reserved_bytes']==8*GIB and ticket['purpose']=='native' and
        ticket['root_commit']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c' and
        ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and ticket['volume_serial']=='CC129017' and
        Path(ticket['registry_directory'])==C/'p8-local-ten596-capacity-v1','original_exact_capacity_ticket')
    return True


def admitted_cases(ctx,support,p,root,*,require_unstarted):
    prefix=root/'Reviews/p8-local-ten597-export-01/raw';proof=support.read(prefix/'verification.json');owner=support.read(prefix/'owner.json')
    need(support.record(prefix/'verification.json')==PROOF and support.record(prefix/'owner.json')==OWNER and
        support.natural(owner) and proof['complete'] is proof['reservations_created'] is True and
        proof['first_claim_consumed'] is proof['Native_executed'] is False and proof['cases']==10 and
        owner['process_times']['creation_filetime']=='134414658266216553' and
        owner['process_times']['exit_filetime']=='134414658856393201','actual_closed597_preparation')
    own=support.read(ctx.own/'source.json');rows=[]
    declared={Path(v['path']).parent.name:v for v in proof['admissions']}
    for span in p['spans_ms']:
        for method in ('teacher_plastic','teacher_frozen'):
            case=f'p8s_span{span}_r01_same_o7_hetero_{method}_seq';path=prefix/case/'admission.json'
            need(support.record(path)=={k:declared[case][k] for k in ('bytes','sha256')},'exact597_admission')
            a=support.read(path);workspace=BASE+case+'-596.json'
            need(a['generated_config_workspace_path']==workspace,'original_published_configuration_path')
            raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],workspace)
            need(len(raw)==a['runtime_case']['bytes'] and __import__('hashlib').sha256(raw).hexdigest()==a['runtime_case']['sha256'],
                'actual_Git_configuration_bytes')
            value=json.loads(raw);claim=mapped(root,a['first_claim'])
            semantics(a,value,span,method,claim_exists=claim.parent.exists() if require_unstarted else False)
            ticket=mapped(root,a['capacity_ticket']['path'])
            need(support.record(ticket)=={k:a['capacity_ticket'][k] for k in ('bytes','sha256')} and
                support.read(ticket)==a['central_capacity_admission']['ticket'],'actual_immutable_reserved_ticket')
            receiver=mapped(root,a['receiver_reference']['path'])
            need(support.record(receiver)=={k:a['receiver_reference'][k] for k in ('bytes','sha256')},'same_complete_receiver_reference')
            rows.append(dict(admission=a,configuration=value,configuration_raw=raw,claim=claim,receiver=receiver,workspace=workspace))
    need(len({r['admission']['physical_execution_sha256'] for r in rows})==len(rows),'distinct_all_case_keys')
    if ctx.node=='AQUA3060':
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'p8-local-ten596-capacity-v1')
        for r in rows:
            a=r['admission'];actual=pool.admit(a['capacity_ticket']['path'],case_id=a['case_id'],
                root_commit=a['central_capacity_admission']['ticket']['root_commit'],
                storage_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',minimum_bytes=8*GIB)
            need(actual['ticket']==a['central_capacity_admission']['ticket'],'still_active_central_allocation')
    return rows


def resources():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),*[(v,ctypes.c_ulonglong) for v in
            ('total_physical','available_physical','total_pagefile','available_pagefile','total_virtual','available_virtual','available_extended')]]
    value=Memory();value.length=ctypes.sizeof(value)
    need(bool(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value))),'actual_memory')
    return dict(total_physical_bytes=value.total_physical,available_physical_bytes=value.available_physical,logical_processors=os.cpu_count())


def resource_reason(p,memory,total,free,*,starting):
    if memory['total_physical_bytes']<29*GIB:return 'physical_host_capacity'
    if memory['available_physical_bytes']<(p['minimum_start_available_bytes'] if starting else p['minimum_run_available_bytes']):return 'minimum_available_physical_memory'
    required=p['minimum_disk_free_bytes']+(p['aggregate_primary_bytes']+p['old_scientific_output_headroom_bytes'] if starting else 0)
    if free<required:return 'minimum_disk_headroom'
    if total>=p['aggregate_primary_bytes']:return 'aggregate_primary_quota'
    return None


def existing_actors(ctx,support):
    helper=load('P8_cohort_old_actors_'+str(os.getpid()),ctx.own/'p8_server15_cohost_resources.py')
    rows=helper.ORIGINALS if ctx.node=='AQUA3060' else [
        dict(directory=str(C/'p8-peer589-minipc-01/owned-job'),identity=dict(pid=13396,
            creation_filetime='134414596747226656',job='Local\\AxoneWorker-18fbb3c0-e835-42f6-9ec1-ebd623370cf3'),limits=CHILD),
        dict(directory=str(C/'p8-peer589-minipc-01/native-gate/process'),identity=dict(pid=4940,
            creation_filetime='134414596899720635',job='Local\\TimeLearner-c160f70c-5217-4645-949a-55b3bf7cf8ea'),limits=NATIVE)]
    return [helper.actor(r['directory'],r['identity'],r['limits']) for r in rows]


def runtime(ctx,support,root):
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    path=root/'Reviews/p8-longwall-runtime519-01/runtime.json' if ctx.node=='AQUA3060' else C/'p8-peer580-minipc-01/runtime.json'
    value=support.read(path);verify_runtime(value)
    need(value['runtime_fingerprint']==FP and source_closure(SDK)==value['source_closure'],'unchanged_scientific_runtime_and_clean_SDK')
    if ctx.node=='MINIPC':
        proof=C/'p8-peer581-minipc-01/verification.json'
        need(support.record(proof)==dict(bytes=890,
            sha256='52e7ad791ed4745ba050fd5712a053c7ec916482091d8e78524e86bdb12b6346') and support.read(proof)['complete'] is True,'independent581_runtime_reading')
        fixture=load('P8_cohort_fixture580_'+str(os.getpid()),ctx.own/'prepare-minipc-runtime580.py')
        need(fixture.fixture_basis()==value['compiled_fixture_context'],'actual_qualified_compiled_fixture_alias')
    return value


def qualify(ctx,support,p,rows):
    a,value=rows[0]['admission'],rows[0]['configuration'];faults=[]
    edits=[('initial',lambda x,y:y['factors'].__setitem__('initial','uniform')),
        ('target_policy',lambda x,y:y['factors'].__setitem__('target_policy','same')),
        ('target',lambda x,y:y['training_binding']['receiver_targets'][0].__setitem__('target_sample_id','matrix_1')),
        ('plasticity',lambda x,y:y['training_binding']['receiver_targets'][0].__setitem__('plasticity_enabled',False)),
        ('teacher',lambda x,y:y['training_binding']['receiver_targets'][0].__setitem__('teacher_enabled',False)),
        ('Test_leak',lambda x,y:y.__setitem__('independent_Test_available_to_training',True)),
        ('node',lambda x,y:x.__setitem__('execution_node','MINIPC')),
        ('attempt',lambda x,y:y.__setitem__('native_attempt_id','another-attempt')),
        ('method',lambda x,y:y['training_binding'].__setitem__('method','managed')),
        ('native_ID',lambda x,y:x.__setitem__('native_ID','Another.Test')),
        ('budget',lambda x,y:x['native_limits'].__setitem__('memory_bytes',5*GIB)),
        ('quantity',lambda x,y:x['central_capacity_admission']['ticket'].__setitem__('reserved_bytes',7*GIB))]
    for label,edit in edits:
        x,y=copy.deepcopy(a),copy.deepcopy(value);edit(x,y)
        try:semantics(x,y,25,'teacher_plastic')
        except ValueError:faults.append(label)
        else:raise ValueError('p8_local_cohort_fault_accepted_'+label)
    try:semantics(a,value,25,'teacher_plastic',claim_exists=True)
    except ValueError:faults.append('existing_claim')
    else:raise ValueError('p8_local_cohort_replay_accepted')
    controls=[]
    for label,available,total,free,starting,expected in [
        ('start_exact',16*GIB,0,100*GIB,True,None),('start_low',16*GIB-1,0,100*GIB,True,'minimum_available_physical_memory'),
        ('run_exact',2*GIB,0,64*GIB,False,None),('run_low',2*GIB-1,0,64*GIB,False,'minimum_available_physical_memory'),
        ('disk_low',16*GIB,0,64*GIB-1,False,'minimum_disk_headroom'),
        ('quota',16*GIB,p['aggregate_primary_bytes'],100*GIB,False,'aggregate_primary_quota')]:
        actual=resource_reason(p,dict(total_physical_bytes=32*GIB,available_physical_bytes=available),total,free,starting=starting)
        need(actual==expected,'resource_control_'+label);controls.append(dict(label=label,reason=actual))
    return dict(complete=True,semantic_faults_rejected=faults,resource_boundary_controls=controls,
        actual_configurations_read=len(rows),Native_executed=False,claims_created=False,
        actual_OwnedCohort_controls592593_not_repeated=True)


def bytes_in(root):
    total=count=0
    for directory,dirs,files in os.walk(root,followlinks=False):
        for name in dirs+files:
            path=Path(directory)/name
            try:info=path.lstat()
            except FileNotFoundError:continue
            need(not path.is_symlink() and not path.is_junction(),'no_primary_reparse_members')
            if path.is_file():total+=info.st_size;count+=1
            need(count<=50000,'bounded_aggregate_file_inventory')
    return total


def qualification_worker(ctx,support,p):
    state=dict(complete=False,finished=False,Native_executed=False,first_claim_consumed=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();root=shared(support,ctx.node)
        rows=admitted_cases(ctx,support,p,root,require_unstarted=True)
        controls=qualify(ctx,support,p,rows)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            controls=controls,models_executed=False,production_dispatch_admitted=False,
            critical_source_records={r['name']:support.record(ctx.own/r['name']) for r in own['files']
                if r['name'] not in (ctx.entry.name,'Register-AxoneOwnedPipeline.ps1')})
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


def case_worker(own,entry):
    # OwnedWorker deliberately sets cwd to this unique job directory.
    directory=Path.cwd().parent;launch=json.loads((directory/'case-launch.json').read_bytes())
    ctx,support,p=context(own,launch['stage'],socket.gethostname().upper(),'dispatch')
    state=dict(kind='axone_P8_local_cohort_case',schema_version=1,complete=False,finished=False,
        Native_executed=False,first_claim_consumed=False,independent_Test_executed=False,full_P8_accepted=False)
    monitor=None
    try:
        descriptor,_=ctx.declaration();root=shared(support,ctx.node)
        rows=admitted_cases(ctx,support,p,root,require_unstarted=False)
        matches=[r for r in rows if r['admission']['case_id']==launch['case_id']];need(len(matches)==1,'one_declared_child')
        row=matches[0];a=row['admission'];claim=row['claim'];need(not claim.parent.exists(),'claim_absent_immediately_before_launch')
        need(directory==Path(launch['primary']) and directory.name==a['attempt_id'] and
            launch['source_root']==descriptor['root_commit'] and launch['source_bin']==descriptor['bin_commit'],'exact_owned_case_directory_and_source')
        state.update(case_id=a['case_id'],attempt_id=a['attempt_id'],producer_root=descriptor['root_commit'],
            producer_bin=descriptor['bin_commit'],physical_execution_sha256=a['physical_execution_sha256'])
        manifest=runtime(ctx,support,root);support.save(directory/'runtime.json',manifest)
        inputs=directory/'inputs';inputs.mkdir(exist_ok=False);data=[]
        for name,filename in [('P8_private_train_cal_case','runtime-case.json'),('P8_receiver_reference','receiver-reference.json')]:
            target=inputs/filename
            if filename=='runtime-case.json':target.write_bytes(row['configuration_raw'])
            else:shutil.copyfile(row['receiver'],target)
            data.append(dict(name=name,**support.ref(target)))
        guard=load('P8_cohort_guard_'+str(os.getpid()),ctx.own/'p8_longwall_output_guard.py')
        memory=load('P8_cohort_memory_'+str(os.getpid()),ctx.own/'p8_server15_cohost_resources.py')
        memory.LANE=dict(name='P8_local_ten597_'+ctx.node,minimum_available_before_start_bytes=2*GIB,
            minimum_available_during_run_bytes=2*GIB,only_own_cancel_file_written=True)
        monitor=memory.MemoryGuard(guard.make_guard(directory,p,manifest),memory_provider=resources)
        support.save(directory/'resource-preflight.json',monitor.preflight())
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(directory/'runtime.json'),
            source_root=str(SDK),expected_test_ids=[ID],maximum_wall_seconds=108000,asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),
            worker_lock=str(directory/'native-worker.lock'),artifact_directories={},data_inputs=data)
        need(supported_specification(specification),'unchanged_supported_scientific_gate');support.save(directory/'gate-specification.json',specification)
        ownership=load('P8_cohort_child_owner_'+str(os.getpid()),ctx.own/'p8_private_claim_ownership.py')
        observed=ownership.current_owner(directory/'owned-job',entry,CHILD)
        need(not (directory/'cohort-cancel.json').exists() and not (directory/'resource-cancel.json').exists(),
            'cohort_has_not_cancelled_this_child')
        first=dict(kind='axone_P8_private_TrainCal_first_physical_claim',schema_version=2,
            physical_execution_sha256=a['physical_execution_sha256'],case_id=a['case_id'],attempt_id=a['attempt_id'],
            execution_node=ctx.node,producer_root=descriptor['root_commit'],producer_bin=descriptor['bin_commit'],
            original_coordinator=observed,original_gate_specification=support.ref(directory/'gate-specification.json'),
            runtime_fingerprint=FP,capacity_admission=a['central_capacity_admission'],data_inputs=data,
            exact_Git_configuration=a['runtime_case'],central597_admission=support.ref(root/'Reviews/p8-local-ten597-export-01/raw'/a['case_id']/'admission.json'),
            aggregate_cohort_binding=launch['aggregate_binding'],automatic_native_retry_allowed=False,
            independent_Test_available_to_training=False,actual_parent_archive=None,full_P8_accepted=False)
        claim.parent.mkdir(parents=True,exist_ok=False);state['first_claim_consumed']=True
        support.save(claim,first);shutil.copyfile(claim,directory/'first-native-claim.json')
        def watch(sample):
            # The parent writes a separate request. Only this child's Native
            # monitor writes resource-cancel, avoiding a two-writer race with
            # the qualified file/memory guard's exclusive-create operation.
            if (directory/'cohort-cancel.json').exists():
                if not monitor.cancel.exists():support.save(monitor.cancel,support.read(directory/'cohort-cancel.json'))
                return
            monitor(sample)
        gate=run_native_gate(directory/'gate-specification.json',directory/'native-gate',monitor=watch,cancel_file=monitor.cancel)
        closed=support.read(directory/'native-gate/process/result.json');state.update(gate=gate,native_process=closed,
            Native_executed=(directory/'native-gate/process/owned-process.json').is_file())
        need(closed['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),
            'closed_Native_including_scientific_negative')
        need(audit_junit(directory/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_exact_case_body')
        runtime(ctx,support,root)
        need(support.record(claim)==support.record(directory/'first-native-claim.json') and
            all(support.record(r['path'])=={k:r[k] for k in ('bytes','sha256')} for r in data),'unchanged_claim_and_inputs')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',
            scientific_reading_complete=False,publication_and_independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    if monitor is not None:
        try:state['resource_report']=monitor.report()
        except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
    state['finished']=True;support.save(directory/'result.json',state);return 0 if state['complete'] else 1


def dispatch_worker(ctx,support,p):
    state=dict(complete=False,finished=False,Native_executed=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();root=shared(support,ctx.node);rows=admitted_cases(ctx,support,p,root,require_unstarted=True)
        qualification_directory=Path(p['qualification']['directory'])
        need(qualification_directory.parent==D/'Reviews' and re.fullmatch('p8-cohort[0-9]+-dispatch-qualification-01',qualification_directory.name),
            'exact_declared_qualification_directory')
        qualification=mapped(root,qualification_directory)/'verification.json'
        qualified=support.read(qualification);qualified_owner=support.read(qualification.parent/'owner.json')
        need(support.record(qualification)==p['qualification']['proof'] and
            support.record(qualification.parent/'owner.json')==p['qualification']['owner'] and
            qualified['producer_root']==p['qualification']['producer_root'] and
            qualified['complete'] is True and qualified['Native_executed'] is qualified['first_claim_consumed'] is False and
            qualified['controls']['actual_configurations_read']==10 and
            len(qualified['controls']['semantic_faults_rejected'])==13 and support.natural(qualified_owner),
            'closed_actual_new_dispatch_semantics_qualification')
        need(len(qualified['critical_source_records'])==10 and
            all(support.record(ctx.own/name)==record for name,record in qualified['critical_source_records'].items()),
            'same_actual_qualified_dispatch_case_and_guard_code')
        runtime(ctx,support,root);previous=existing_actors(ctx,support)
        primary=D/'Cohorts/p8-local-ten597-aqua3060-01' if ctx.node=='AQUA3060' else ctx.out/'cases'
        primary.mkdir(parents=True,exist_ok=False)
        reason=resource_reason(p,resources(),0,shutil.disk_usage(primary).free,starting=True);need(reason is None,'host_preflight_'+str(reason))
        ownership=load('P8_cohort_parent_owner',ctx.own/'p8_private_claim_ownership.py')
        aggregate=ownership.current_owner(ctx.job,ctx.entry,p['limits'])
        aggregate_ref=support.save(ctx.out/'aggregate-preflight.json',dict(complete=True,current_owned_aggregate=aggregate,
            memory=resources(),old_actors=previous,old_slot_budget_bytes=8*GIB,new_aggregate_budget_bytes=12*GIB,
            primary_root=str(primary),new_lane_lock=str(C/('p8-local-ten597-'+ctx.node.lower()+'.lock')),
            old_locks_or_limits_modified=False,qualification=support.ref(qualification)))
        core=load('P8_cohort_scheduler',ctx.own/'p8_owned_cohort.py')
        bounded=load('P8_cohort_membership',ctx.own/'bounded_windows_job_membership.py')
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
        specifications=[];observations={};completed=set();last=[0.]
        for row in rows:
            a=row['admission'];directory=primary/a['attempt_id'];directory.mkdir(exist_ok=False)
            support.save(directory/'case-launch.json',dict(stage=ctx.stage,case_id=a['case_id'],primary=str(directory),
                source_root=own['root_commit'],source_bin=own['bin_commit'],aggregate_binding=aggregate_ref))
            specifications.append(dict(id=a['case_id'],worker=dict(python=sys.executable,entry=ctx.own/'execute-local-cohort-case.py',
                arguments=['--worker'],output=directory/'owned-job',**CHILD)))
        def factory(**arguments):
            job=OwnedWorker(**arguments);obs=[];bounded.install(job,obs);observations[str(job.output)]=obs;return job
        def request_cancel(spec,reason):
            path=Path(spec['worker']['output']).parent/'cohort-cancel.json'
            if not path.exists():support.save(path,dict(kind='axone_P8_owned_cohort_cancel',reason=reason,only_own_case=True))
        def tick(active,finished):
            for record in finished:
                if record['id'] in completed:continue
                completed.add(record['id']);case=next(s for s in specifications if s['id']==record['id'])
                directory=Path(case['worker']['output']).parent
                support.save(directory/'owner.json',record['result'])
                result=support.read(directory/'result.json') if (directory/'result.json').is_file() else None
                execution=directory/'execution-context';execution.mkdir(exist_ok=False)
                for name in [r['name'] for r in own['files']]+['source.json','protocol.json','source-packet-verification.json']:
                    before=support.record(ctx.own/name);shutil.copyfile(ctx.own/name,execution/name)
                    need(support.record(execution/name)==before,'exact_closed_child_execution_context')
                support.save(directory/'closed-controller.json',dict(complete=record['result']['all_processes_closed'],
                    producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_closed_owner=record['result'],
                    case_result=support.ref(directory/'result.json') if result is not None else None,
                    case_complete=result is not None and result['complete'],Native_replayed=False,
                    scientific_reading_complete=False,original_primary=str(directory)))
            if time.monotonic()-last[0]<1.:return {}
            last[0]=time.monotonic();memory=resources();total=bytes_in(primary);free=shutil.disk_usage(primary).free
            reason=resource_reason(p,memory,total,free,starting=False)
            # A cohort heartbeat is bounded metadata, never a proof of exit.
            if not hasattr(tick,'last_heartbeat') or time.monotonic()-tick.last_heartbeat>=60 or reason:
                tick.last_heartbeat=time.monotonic();raw=(json.dumps(dict(utc_unix=time.time(),active=active,
                    finished=list(completed),memory=memory,total_primary_bytes=total,free_bytes=free,stop_reason=reason))+'\n').encode()
                need(len(raw)<=16384,'bounded_heartbeat')
                with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw)
            return {key:reason for key in active} if reason else {}
        with exclusive_dispatch(C/('p8-local-ten597-'+ctx.node.lower()+'.lock')):
            result=core.OwnedCohort(root=primary,maximum_parallel=len(rows),maximum_wall_seconds=118800,
                cancellation_grace_seconds=30.,poll_seconds=.25,factory=factory,on_tick=tick,request_cancel=request_cancel).run(specifications)
        tick({},tuple(result['results']))
        support.save(ctx.out/'orchestration.json',result)
        support.save(ctx.out/'case-membership-query.json',observations)
        state.update(complete=result['execution_complete'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            Native_executed=any((Path(s['worker']['output']).parent/'native-gate/process/owned-process.json').exists() for s in specifications),
            original_primary_root=str(primary),all_cases_closed=result['all_started_jobs_closed'],
            all_case_controllers_success=result['all_case_success'],publication_and_independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'result.json',state);return 0 if state['complete'] else 1


def main(own,stage,node,mode):
    ctx,support,p=context(own,stage,node,mode)
    if sys.argv[1:]==['--worker']:
        return qualification_worker(ctx,support,p) if mode=='qualify' else dispatch_worker(ctx,support,p)
    need(not sys.argv[1:],'explicit_entry')
    return ctx.run()
