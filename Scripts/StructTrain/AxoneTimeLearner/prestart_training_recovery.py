"""Finite 01 -> 02 admission for ten proven P4 failures before any C++ start.

Original claims and archives stay immutable. This cannot authorize another
Train after a started process, an unknown capture, or a further failure.
"""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess

ROOT='11b4de07979ee7cf3f16d844e80a670a31b5f70a'
ORIGINAL_ACTOR='951c8578313babc13955952946e763838ba448b8'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P4/prestart-recovery-v1/plan.json'
IDS={f'axone_span200_c25pf_rs_hetero_s{i:02}_b2048':f'am-11b4de07-{198+i:03}-01' for i in range(10)}
CTL=Path(r'C:\Projects\nmsdk-axone-control')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value,reason):
    if not value:raise RuntimeError('prestart_recovery_'+reason)

def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    path=Path(path).resolve(strict=True);raw=path.read_bytes()
    return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def checked_reference(row,root):
    path=Path(row['path']).resolve(strict=True)
    need(path.is_relative_to(root) and not path.is_symlink() and not path.is_junction() and record(path)==row,'reference_changed')
    return path

def successor(original):
    need(original in IDS.values(),'original_attempt_not_in_finite_scope')
    return original[:-2]+'02'

def original_status(result,pointer_status,*,has_native_directory):
    need(result.get('kind')=='axone_server15_native_gate' and result.get('source_commit')==ROOT and
        result.get('complete') is False and result.get('native_checks_passed') is False and
        result.get('error')=="No module named 'registered_capture_supervision'" and
        'import registered_capture_supervision' in result.get('traceback','') and
        pointer_status.get('role')=='native' and pointer_status.get('native_checks_passed') is False and
        pointer_status.get('process_closure')=='not_started' and has_native_directory is False,
        'original_cpp_must_have_never_started')


def verify(plan_path,bin_commit,*,data,source,config,condition,seal):
    """Re-read original closure and publication; return no execution authority."""
    plan_path=Path(plan_path).resolve(strict=True);data=Path(data).resolve(strict=True);source=Path(source).resolve(strict=True)
    need(plan_path.is_relative_to(CTL) and re.fullmatch('[0-9a-f]{40}',bin_commit or ''),'published_plan_arguments')
    raw=subprocess.check_output([GIT,'-C',str(CACHE/'Bin'),'show',bin_commit+':'+BASE],creationflags=0x08000000)
    need(plan_path.read_bytes().replace(b'\r\n',b'\n')==raw,'unpublished_plan')
    plan=json.loads(raw);case=condition['id'];original=IDS.get(case)
    need(plan['kind']=='axone_p4_prestart_recovery_plan' and plan['schema_version']==1 and
        plan['compiled_root_commit']==ROOT and plan['runtime_execution_allowed'] is True and
        plan['source_failure']=='isolated_python_auxiliary_import_before_cpp' and
        plan['maximum_successor_attempts']==1 and plan['previous_training_may_be_repeated'] is False and
        set(plan['cases'])==set(IDS) and original is not None,'finite_plan_scope')
    row=plan['cases'][case]
    need(row['original_attempt_id']==original and row['successor_attempt_id']==successor(original),'one_successor_only')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner import main_training_claim as claims
    closure=source_closure(source);need(closure['root']['head']==ROOT,'frozen_compiled_source_changed')
    group_pointer=checked_reference(plan['original_group_pointer'],data/'Seals')
    with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,
        archive_id=plan['archive_id'],verify_pointer=group_pointer,maximum_bytes=128*1024**2,maximum_files=30000))
    group_folder=data/read(group_pointer)['attempt_relative'];group=read(group_folder/'result.json')
    need(group['kind']=='axone_main_native_group_execution' and group['root_commit']==ROOT and
        group['finished'] is True and group['native_group_complete'] is False and
        group['all_owned_worker_jobs_closed'] is True and set(group['cases'])==set(IDS) and
        group['auxiliary_group_producer']['root_commit']==ORIGINAL_ACTOR,'original_group_not_closed')
    capture=read(group_folder/'group-capture.json');registry=Path(capture['directory']).resolve(strict=True)
    need(registry.is_relative_to(data/'GroupWorkers'),'original_registry_scope')
    files={str(p.resolve(strict=True)):p for p in registry.rglob('*') if p.is_file()}
    need(set(files)=={r['path'] for r in capture['files']} and all(record(files[r['path']])==r for r in capture['files']),
        'original_registry_changed')
    kernel=read(registry/'groups'/group['group_id']/'state.json')
    need(kernel['state']=='closed' and kernel['closure']['mode']=='owned_jobs_closed' and
        len(kernel['closure']['jobs'])==10 and all(j['pids']==[] for j in kernel['closure']['jobs']),
        'original_kernel_jobs_not_empty')
    job_path=checked_reference(plan['original_group_owned_job'],data/'Reviews');job=read(job_path)
    need(job['kind']=='axone_windows_owned_worker_result' and job['all_processes_closed'] is True and
        job['returncode']==1 and job['validity']=='valid' and not job['descendants_terminated'] and job['child_resumed'] is True and
        job['job_pids_after_main_signal']==[] and job['descendants_at_main_exit']==[],
        'original_outer_job_not_naturally_closed')
    native_pointer=checked_reference(row['original_native_pointer'],data/'Seals')
    with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,
        archive_id=plan['archive_id'],verify_pointer=native_pointer,maximum_bytes=16*1024**3,maximum_files=30000))
    pointer=read(native_pointer);native=data/pointer['attempt_relative']
    need(pointer['attempt_relative']=='NativeChecks/'+original and group['cases'][case]['attempt_id']==original,
        'original_native_identity')
    terminal=read(native/'result.json');original_status(terminal,pointer['status'],has_native_directory=(native/'native-gate').exists())
    gate_bytes=subprocess.check_output([GIT,'-C',str(CACHE),'show',ORIGINAL_ACTOR+
        ':Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'],creationflags=0x08000000)
    gate_path=checked_reference(plan['original_gate_source'],CTL)
    need(gate_path.read_bytes()==gate_bytes and str(gate_path) in terminal['traceback'],
        'original_gate_not_the_published_prestart_actor')
    need(terminal['selected_test_id']=='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+case,
        'original_selected_condition_changed')
    claim=claims.existing(CTL/'main-training-primary-claims-v1',condition,config['receiver_reference']['archive_sha256'],original)
    need(record(claim)==row['original_primary_claim'] and read(claim)['root_commit_at_dispatch']==ROOT,
        'original_primary_claim_changed')
    return dict(kind='axone_p4_prestart_recovery_admission',schema_version=1,case_id=case,
        compiled_root_commit=ROOT,original_attempt_id=original,successor_attempt_id=successor(original),
        plan=record(plan_path),plan_bin_commit=bin_commit,original_native_pointer=record(native_pointer),
        original_group_pointer=record(group_pointer),original_group_owned_job=record(job_path),original_primary_claim=record(claim),
        original_cpp_started=False,previous_training_repeated=False,primary_claim_released=False,
        further_successor_authorized=False,expiry_releases_claim=False,source_change_releases_claim=False)


def select_attempt(arguments,*,data,source,config,condition,seal,normal_attempt):
    plan=getattr(arguments,'prestart_recovery_plan',None);commit=getattr(arguments,'prestart_recovery_bin_commit',None)
    need((plan is None)==(commit is None),'paired_arguments_required')
    if plan is None:return normal_attempt,None
    admission=verify(plan,commit,data=data,source=source,config=config,condition=condition,seal=seal)
    need(normal_attempt==admission['original_attempt_id'],'original_attempt_derivation_changed')
    return admission['successor_attempt_id'],admission


def successor_guard_path(admission):
    directory=CTL/'main-training-prestart-recovery-claims-v1'
    identity=hashlib.sha256(admission['original_primary_claim']['sha256'].encode()).hexdigest()
    return directory/identity/'claim.json'


def acquire_successor(admission):
    """A second permanent guard; no expiry and no deletion of the first claim."""
    claim=successor_guard_path(admission);claim.parent.parent.mkdir(exist_ok=True);path=claim.parent
    need(not claim.parent.parent.is_symlink() and not claim.parent.parent.is_junction(),'successor_registry_reparse')
    try:path.mkdir()
    except FileExistsError as error:raise RuntimeError('prestart_recovery_successor_already_claimed_no_retry') from error
    with claim.open('x') as stream:
        json.dump(admission,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    return claim
