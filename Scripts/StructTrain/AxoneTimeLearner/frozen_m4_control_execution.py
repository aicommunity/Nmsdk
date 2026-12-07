"""Published external control execution and exact requests; compiled SDK unchanged."""
from copy import deepcopy
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from contextlib import redirect_stdout
from types import SimpleNamespace

sys.dont_write_bytecode=True
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
sys.path[:0]=[str(Path(__file__).parent),str(SDK),str(SDK/SCRIPTS)]
import frozen_m4_control_group as g
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load,private,record
from Scripts.StructTrain.TimeLearner.windows_process import _Windows

C=g.C;D=g.D;GIT=g.GIT;ROOT=g.h.ROOT
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
OWN=C/'frozen-control297-source-01'
REVIEW=D/'Reviews/frozen-control297-source-01'
PREPARED=D/'Reviews/frozen-m4-control293-source-01/plan.json'
PLAN_RECORD=dict(bytes=3562,sha256='8dcb2e984ceb91d5b3a9eea4b5a6c63a1439b15a9e9ec5fc3a0922777be4ead1')
WORKSPACE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/native-group-control-2d04abb4-v3/plan.json'
PROFILE='frozen-sdk-explicit-external-control-dispatch-v1'
RUNTIME=D/'Runtime/2d04abb4-shared-m4-projection-01'
CACHE=Path(r'C:\Projects\nmsdk-axone-builds\2d04abb4-axone-shared-release-01\CMakeCache.txt')
EXECUTION='native-group-control-2d04abb4-execution-01'
NAMES=['serial_0',*['parallel_'+str(i) for i in range(10)]]


def need(value,reason):
    if not value:raise ValueError('frozen_control_execution_'+reason)


def read(path):
    path=Path(path);need(0<path.stat().st_size<=1024**2,'metadata_size')
    return load(path)


def plain_record(path):
    value=record(path);return {k:value[k] for k in ('bytes','sha256')}


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def plan(prepared,producer_root):
    need(type(producer_root) is str and re.fullmatch('[0-9a-f]{40}',producer_root),'producer_root')
    need(prepared.get('runtime_execution_allowed') is False and prepared.get('case_ids')==NAMES and
        prepared.get('parallel_workers')==10 and prepared.get('M')==4 and prepared.get('frequency_hz')==20000 and
        prepared.get('end_tick')==30000 and prepared.get('windows_per_case')==9 and
        prepared.get('execution_limits')==g.h.LIMITS and prepared.get('baseline_manifest_sha256')==g.h.BASELINE and
        prepared.get('worker_tree_memory_bytes')==5*1024**3//4 and prepared.get('group_memory_capacity_bytes')==13*1024**3 and
        prepared.get('coordinator_memory_bytes')==1024**3//2 and prepared.get('worker_maximum_wall_seconds')==4200 and
        prepared.get('compiled_source_root')==ROOT and prepared.get('external_metadata_binding',{}).get('kind')==g.h.PROFILE,
        'prepared_experiment')
    value=deepcopy(prepared)
    value.update(runtime_execution_allowed=True,schema_version=3,dispatcher_profile=PROFILE,dispatcher_producer_root=producer_root,
        source_preparation_plan=dict(bin_commit=g.BIN,workspace_path=g.h.WORKSPACE.removeprefix('Bin/')+'plan.json',**PLAN_RECORD),
        closed_reserved_sequence_boundary_required=True,full_P8_accepted=False)
    return value


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def context():
    """Require both a closed source qualification and exact Bin publication."""
    declaration=read(OWN/'source.json');root=declaration['root_commit']
    proof_path=REVIEW/'verification.json';proof=read(proof_path);owner=read(C/'frozen-control297-owner-01/result.json')
    need(proof['finished'] and proof['complete'] and proof['producer_root']==root and
        owner['finished'] and owner['complete'] and natural(owner['owned_job']) and
        owner['verification']==record(proof_path),'qualified_sources')
    for row in proof['source_records']:
        path=REVIEW/'source'/row['workspace_path']
        need(plain_record(path)=={k:row[k] for k in ('bytes','sha256')},'source_bytes')
        raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',root+':'+row['workspace_path']],creationflags=0x08000000)
        need(raw==path.read_bytes(),'source_git_provenance')
    need(Path(__file__).resolve()==(REVIEW/'source'/SCRIPTS/'frozen_m4_control_execution.py').resolve(),'qualified_module_location')
    need(plain_record(PREPARED)==PLAN_RECORD,'prepared_plan_bytes')
    expected=plan(read(PREPARED),root)
    publication=read(OWN/'publication.json')
    need(publication['workspace_path']==WORKSPACE,'published_plan_path')
    raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',
        publication['bin_commit']+':'+WORKSPACE],creationflags=0x08000000)
    need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==publication['record'] and
        json.loads(raw)==expected and plain_record(REVIEW/'plan.json')==publication['record'],'published_execution_plan')
    group_path=D/'Reviews/external-control296-source-01/verification.json';group=read(group_path)
    group_owner=read(C/'external-control296-owner-01/result.json')
    need(group['complete'] and group['finished'] and group_owner['complete'] and natural(group_owner['owned_job']) and
        group_owner['verification']==record(group_path) and group['source_tests']==dict(tests_run=15,failures=0,errors=0,skipped=0),
        'qualified_group_adapter')
    group_refs={r['workspace_path']:r for r in group['source_records']}
    for name in ('frozen_m4_control_group.py','frozen_m4_control_metadata.py'):
        need(plain_record(Path(__file__).with_name(name))=={k:group_refs[SCRIPTS+name][k] for k in ('bytes','sha256')},'unchanged_group_adapter')
    recipe=g.external_protocol_valid(g.PROTOCOL,g.h.TEST)
    return dict(root=root,plan=expected,plan_record=record(REVIEW/'plan.json'),recipe=recipe,qualification=record(proof_path))


def labels(case):
    need(case in NAMES,'case_id')
    return 's0' if case=='serial_0' else 'p'+case.removeprefix('parallel_')


def request_value(case,capacity_ticket_record,ctx,sequence_owner,expected_sequence_root):
    suffix=labels(case)
    return dict(kind='axone_frozen_m4_control_slot_request',schema_version=1,case_id=case,
        source_root=str(SDK),root_commit=ROOT,data_root=str(D),archive_id=ARCHIVE,
        runtime=str(D/'Runtime'/('ngc-2d04abb4-'+suffix)),cache=str(CACHE),external_protocol=record(g.PROTOCOL),
        selected_test_id=g.h.TEST,attempt_id='ngc-2d04abb4-'+suffix+'-01',capacity_ticket=deepcopy(capacity_ticket_record),
        producer_root_commit=ctx['root'],source_qualification=deepcopy(ctx['qualification']),execution_plan=deepcopy(ctx['plan_record']),
        sequence_owner=str(sequence_owner),expected_sequence_root=expected_sequence_root)


def request_valid(value,ctx):
    need(type(value) is dict and value.get('case_id') in NAMES,'request_case')
    ticket=D/'Reservations/MainDisk'/('ngc-2d04abb4-'+labels(value['case_id'])+'-01.json')
    ref=value.get('capacity_ticket',{})
    need(type(ref) is dict and set(ref)=={'path','bytes','sha256'} and ref['path']==str(ticket) and
        type(ref['bytes']) is int and 0<ref['bytes']<=1024**2 and type(ref['sha256']) is str and
        re.fullmatch('[0-9a-f]{64}',ref['sha256']),'capacity_ticket_record')
    need(value==request_value(value['case_id'],ref,ctx,value.get('sequence_owner'),value.get('expected_sequence_root')),'exact_slot_request')
    need(type(value['expected_sequence_root']) is str and re.fullmatch('[0-9a-f]{40}',value['expected_sequence_root']),'expected_sequence_root')
    owner=private(value['sequence_owner']).resolve()
    need(owner.name=='result.json' and owner.parent.parent==C,'sequence_owner_scope')
    return ticket


def gate_command(value,native_group_ticket,python):
    labels(value['case_id'])
    parallel=value['case_id'].startswith('parallel_')
    need(parallel==(native_group_ticket is not None),'parallel_slot_requires_ticket')
    command=[str(python),'-I','-S','-B',str(SDK/SCRIPTS/'Run-Server15NativeGate.py'),
        '--source-root',str(SDK),'--runtime',value['runtime'],'--cache',str(CACHE),
        '--protocol',value['external_protocol']['path'],'--data-root',str(D),'--output',str(D/'NativeChecks'/value['attempt_id']),
        '--archive-id',ARCHIVE,'--expected-root-commit',ROOT,'--partition','all','--case-id',g.h.TEST,
        '--wall-seconds','3600','--memory-bytes',str(1024**3),'--study-capacity-reservation',value['capacity_ticket']['path']]
    if parallel:command+=['--native-group-ticket',str(native_group_ticket)]
    return command


def authorize_boundary(sequence_owner,expected_root,*,verify_seals=False):
    """Require the actual closed216/13 boundary and live reservation holder."""
    helper_path=D/'Reviews/shared-m4-controls292-source-01/source'/SCRIPTS/'shared_m4_control_pipeline.py'
    raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',
        'c19555d3cf07641a85362e4309175b44b24dff97:'+SCRIPTS+'shared_m4_control_pipeline.py'],creationflags=0x08000000)
    need(raw==helper_path.read_bytes(),'qualified_boundary_helper')
    helper=module('frozen297_closed_boundary',helper_path)
    owner_path=Path(sequence_owner);owner=read(owner_path);ready=read(owner_path.parent/'ready.json')
    parents=[read(C/n) for n in ('private-peer175266-native-owner-01/result.json','interleaved195270-native-owner-02/result.json')]
    helper.boundary(owner,ready,parents,expected_root)
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
    handle=opening(0x101000,False,ready['pid'])
    try:need(handle and api.running(handle) and api.identity(handle)==ready['identity'],'live_reserved_parent')
    finally:
        if handle:api.close(handle)
    need(g.common._lock_is_held(C/'main-peer-queue-node-n15.lock') and
        g.common._lock_is_held(C/'local-evaluation-admission-worker.lock'),'parent_reservations_not_held')
    seal=module('frozen297_stage_sealer',SDK/SCRIPTS/'Seal-Server15Attempt.py')
    for key,attempt in (('shared216','shared-training-foundations216-3fad7436-01'),('targeted13','bank-targeted13-4429c5d8-01')):
        need(read(D/'Reviews'/attempt/'result.json')==owner['stages'][key]['native_owned_job'],'original_stage_actual_job')
        if verify_seals:
            with redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=D,archive_id=ARCHIVE,
                verify_pointer=D/'Seals'/attempt/'pointer.archive.json',maximum_bytes=8*1024**3,maximum_files=1000000))
    return dict(sequence_owner=record(owner_path),ready=record(owner_path.parent/'ready.json'),stages_closed=True)
