"""Operational source/phase binding around the unchanged first full P7 control.

Plans and closed-record checks never grant scientific execution. The caller
must run the declared frozen commands in owned Jobs and retain every failure.
"""
import copy
import hashlib
from pathlib import PureWindowsPath
import re

import p7_recovered_control_runtime_guard as guard

C,D=guard.C,guard.D
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
FROZEN_ROOT='3ea7f8fafdb6d8eaf4475211ccc97831e380fd02'
TREES={SCRIPTS.rstrip('/'):'56eabfdfa6e783e172d514bd23e579268942c138',
       'Scripts/StructTrain/TimeLearner':'157a8b40b502ad46a979c2006601d86af0692eaf'}
FILES=('run_robustness_control_controller.py','run_robustness_control_slot.py',
       'Run-Server15NativeGate.py','run_robustness_control_aggregate.py',
       'Analyze-Server15RobustnessControlAggregate.py','robustness_control_aggregate.py',
       'robustness_group_admission.py','Seal-Server15Attempt.py')
PHASES=('preflight','control','aggregate','postflight')
QUALIFIED_TEST_CASES=21
GIB=1024**3
LIMITS={'preflight':(GIB,16,3600),'control':(26*GIB,128,391000),
        'aggregate':(4*GIB,32,5400),'postflight':(3*GIB,16,7200)}


def need(condition,reason):
    if not condition:raise ValueError('P7_operational_'+reason)


def check_source(before, records, *, actual_bytes, frozen_blob, tree):
    """Keep physical bytes and Git origin distinct for canonical text CRLF."""
    ctx=before['context'];root=guard.bridge.win(ctx['source_root'])
    need(before['complete'] is True and before['closed_artifact451_and_negative449_bound'] is True and
        before['physical_inputs_rehashed'] is True and before['native_execution_authorized'] is False,
        'real_preflight_scope')
    need(type(records) is dict and set(records)==set(FILES),'exact_frozen_producers')
    need(all(tree(workspace)==oid for workspace,oid in TREES.items()),'frozen_script_trees')
    checked={}
    for name in FILES:
        ref=guard.artifacts.ref(records[name],root/(SCRIPTS+name))
        raw=actual_bytes(ref);original=frozen_blob(SCRIPTS+name)
        need(type(raw) is bytes and type(original) is bytes and len(raw)==ref['bytes'] and
            hashlib.sha256(raw).hexdigest()==ref['sha256'] and
            raw.replace(b'\r\n',b'\n')==original.replace(b'\r\n',b'\n'),'physical_frozen_producer_'+name)
        checked[name]=dict(physical_reference=copy.deepcopy(ref),
            canonical_lf_sha256=hashlib.sha256(original.replace(b'\r\n',b'\n')).hexdigest())
    return dict(complete=True,frozen_root=FROZEN_ROOT,execution_root=ctx['execution_root'],
        producers=checked,script_trees=dict(TREES),original_physical_bytes_preserved=True,
        native_execution_authorized=False,scientific_P7_admitted=False)


def plan(before, source_binding, python):
    ctx=before['context'];family=before['control_family'];root=guard.bridge.win(ctx['source_root'])
    condition=before['controlled_condition_id']
    need(re.fullmatch('p7wc-'+ctx['execution_root'][:8]+'-[0-9a-f]{12}',family) and
        family=='p7wc-'+ctx['execution_root'][:8]+'-'+hashlib.sha256(condition.encode()).hexdigest()[:12],
        'control_family')
    need(source_binding['complete'] is True and source_binding['execution_root']==ctx['execution_root'] and
        source_binding['frozen_root']==FROZEN_ROOT and source_binding['script_trees']==TREES and
        set(source_binding['producers'])==set(FILES),'bound_frozen_source')
    need(guard.bridge.win(python['path'])==PureWindowsPath(
        'C:/Users/User/AppData/Local/Programs/Python/Python313/python.exe') and
        type(python['bytes']) is int and python['bytes']>0 and re.fullmatch('[0-9a-f]{64}',python['sha256']),
        'declared_python')
    execution=D/'Seals'/(family+'-execution-01')/'pointer.archive.json'
    aggregate=D/'Seals'/(family+'-aggregate-01')/'pointer.archive.json'
    commands={
        'control':dict(entry=str(root/(SCRIPTS+'run_robustness_control_controller.py')),
            arguments=['--source-root',str(root),'--data-root',str(D),'--runtime',str(guard.bridge.ARTIFACT_RUNTIME),
                       '--cache',before['input_references']['cache']['path'],'--root-commit',ctx['execution_root']],
            memory_bytes=24*GIB,maximum_processes=96,maximum_wall_seconds=216600),
        'aggregate':dict(entry=str(root/(SCRIPTS+'run_robustness_control_aggregate.py')),
            arguments=['--source-root',str(root),'--data-root',str(D),'--execution-pointer',str(execution),'--analysis-number','1'],
            memory_bytes=3*GIB,maximum_processes=16,maximum_wall_seconds=3900)}
    for name,value in commands.items():
        value['python']=copy.deepcopy(python)
        value['entry_reference']=copy.deepcopy(source_binding['producers'][PureWindowsPath(value['entry']).name]['physical_reference'])
    return dict(kind='axone_bound_P7_control_operational_plan',schema_version=1,
        execution_root=ctx['execution_root'],control_family=family,controlled_condition_id=condition,
        original_execution_pointer=str(execution),original_analysis_pointer=str(aggregate),
        source_binding=copy.deepcopy(source_binding),commands=commands,phases=list(PHASES),
        permanent_claim_directory=str(C/'p7-recovered-control452-claims-v1'/family),
        control_counts=dict(serial=1,parallel=10,scientific_primary_replicates=0),
        automatic_native_retry_allowed=False,scientific_P7_admitted=False)


def phase_paths(phase):
    need(phase in PHASES,'known_phase')
    prefix='p7-recovered-control452-'+phase
    return dict(source=str(C/(prefix+'-source-01')),owner=str(C/(prefix+'-owner-01/result.json')),
        job=str(C/(prefix+'-job-01')),output=str(D/'Reviews'/(prefix+'-01')))


def closed_phase(phase, owner, proof, identity, request, *, entry, python):
    paths=phase_paths(phase);memory,processes,wall=LIMITS[phase]
    need(owner['complete'] is True and owner['finished'] is True and guard.natural(owner['owned_job']) and
        owner['phase']==phase and proof['phase']==phase and proof['complete'] is True and proof['finished'] is True and
        proof['scientific_P7_admitted'] is False,'closed_previous_phase')
    job=owner['owned_job'];times=job['process_times']
    need(job['job_name']==identity['job_name']==request['job_name'] and
        times['creation_filetime']==identity['creation_filetime'] and type(identity['pid']) is int and identity['pid']>0,
        'closed_phase_kernel_identity')
    need(request['memory_bytes']==memory and request['maximum_processes']==processes and
        request['maximum_wall_seconds']==wall and request['working_directory']==paths['job'] and
        request['entry']==dict(path=entry['path'],size=entry['bytes'],sha256=entry['sha256']) and
        request['python']==dict(path=python['path'],size=python['bytes'],sha256=python['sha256']) and
        request['arguments']==['--worker'],'closed_phase_entry_and_limits')
    return dict(complete=True,phase=phase,original_worker_creation_filetime=times['creation_filetime'],
        natural_closed=True,scientific_P7_admitted=False)


def child_job(plan, phase, job, identity, request):
    need(phase in ('control','aggregate'),'child_phase')
    spec=plan['commands'][phase]
    need(guard.natural(job) and job['job_name']==identity['job_name']==request['job_name'] and
        job['process_times']['creation_filetime']==identity['creation_filetime'] and
        type(identity['pid']) is int and identity['pid']>0,'natural_frozen_child')
    need(request['entry']==dict(path=spec['entry'],size=spec['entry_reference']['bytes'],sha256=spec['entry_reference']['sha256']) and
        request['python']==dict(path=spec['python']['path'],size=spec['python']['bytes'],sha256=spec['python']['sha256']) and
        request['arguments']==spec['arguments'] and all(request[name]==spec[name] for name in
            ('memory_bytes','maximum_processes','maximum_wall_seconds')),'exact_frozen_child_request')
    return dict(complete=True,phase=phase,natural_closed=True,frozen_entry_and_arguments_bound=True)


def after_owned_aggregate(spec,before,plan,io,*,verify_control):
    """Use unchanged verify_control, which performs the full fresh aggregate read.

    Only after that succeeds can its already bound original component be
    returned to guard425. Reading a green summary without this call is invalid.
    """
    root=before['context']['source_root'];admissions=[]
    analysis_ref=None
    def full_readback(data,execution):
        nonlocal analysis_ref
        admitted=verify_control(data,root,plan['execution_root'],plan['original_analysis_pointer'],str(execution))
        need(admitted['runtime_execution_authorized'] is True and admitted['live_quantity_registry_rechecked'] is True and
            admitted['source_commit']==plan['execution_root'] and admitted['workers']==10,
            'fresh_frozen_control_admission')
        analysis_ref=guard.artifacts.ref(admitted['control_analysis_pointer'],guard.bridge.win(plan['original_analysis_pointer']))
        need(guard.bridge.win(admitted['control_execution_pointer']['path'])==guard.bridge.win(plan['original_execution_pointer']),
            'same_original_execution')
        pointer=io.bound(analysis_ref)
        need(pointer['attempt_relative']=='Experiments/'+plan['control_family']+'-aggregate-01','original_owned_analysis_scope')
        component=io.json(str(D/pointer['attempt_relative']/'analysis/result.json'))
        admissions.append(copy.deepcopy(admitted))
        return component
    execution_ref=io.reference(plan['original_execution_pointer'])
    result=guard.postflight(spec,before,execution_ref,io,aggregate_readback=full_readback)
    need(len(admissions)==1 and analysis_ref is not None,'one_full_frozen_control_read')
    io.bound(analysis_ref)
    result.update(original_owned_aggregate_bound=True,original_owned_aggregate_reference=analysis_ref,
        frozen_control_admission=admissions[0],fresh_full_frozen_verify_control_calls=1,
        original_frozen_scripts_modified=False,scientific_P7_admitted=False)
    return result
