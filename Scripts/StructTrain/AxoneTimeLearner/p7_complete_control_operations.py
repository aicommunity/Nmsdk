"""Four owned P7 control phases using actual closed465 complete-corpus codegen.

Retain the qualified461 scoped64 actors and all original neural algorithms.
Only the declared runtime/provenance, actor locations and family are new.
"""
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
import unittest

C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p7-complete-control466-source-01'
RETAINED=C/'p7-input-control460-source-02'
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e')
VIEW=SDK.parent/'4683d09e-p7read-01'
CACHE=C.parent/'nmsdk-axone-timelearner'
GIB=1024**3
PHASES=('preflight','control','aggregate','postflight')
ENTRIES={phase:name+'-p7-complete466.py' for phase,name in
    (('preflight','prepare'),('control','run'),('aggregate','aggregate'),('postflight','read'))}
ACTORS={role:role.replace('_','-')+'-p7-complete466.py' for role in
    ('controller','aggregate','reader','slot','gate','case_reader')}
ACTORS['aggregate']='aggregate-owner-p7-complete466.py'
_LEGACY=None
_BASE=None
_PLAN=None


def need(condition,reason):
    if not condition:raise ValueError('P7_complete_operations_'+reason)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def legacy():
    global _LEGACY,_BASE,_PLAN
    if _LEGACY is None:
        path=RETAINED/'p7_input_control_operations.py';source=json.loads((RETAINED/'source.json').read_bytes())
        row=next(r for r in source['files'] if r['name']==path.name)
        need(source['root_commit']=='e0ae2e41ca1e459cae1af3a48c240c14a3125381','qualified461_source')
        git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
        raw=subprocess.run([str(git),'-C',str(CACHE),'show',source['root_commit']+':'+row['workspace_path']],
            capture_output=True,timeout=60,creationflags=0x08000000)
        need(raw.returncode==0 and raw.stdout==path.read_bytes(),'qualified461_bytes')
        module=load('P7_complete466_qualified461_operations',path)
        _LEGACY=module;_PLAN=module.plan_for
        module.OWN=OWN;module.ENTRIES=ENTRIES;module.ACTORS=ACTORS
        module.locations=locations;module.source_binding=source_binding;module.plan_for=plan_for;module.phase_worker=phase_worker
        op=module.operations();_BASE=op.base_preflight;op.base_preflight=base_preflight
    return _LEGACY


def locations(phase):
    need(phase in PHASES,'known_phase');stem='p7-complete-control466-'+phase
    return C/(stem+'-owner-01'),C/(stem+'-job-01'),D/'Reviews'/(stem+'-01')


def source_binding():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060' and
        Path(__file__).resolve()==OWN/'p7_complete_control_operations.py','actual_server_operations')
    module=legacy();op=module.operations();p,qualified=op.library();source=module.read(OWN/'source.json')
    expected={'p7_complete_control_operations.py','p7_complete_control_runtime.py','p7_input_execution_adapter.py',
        'p7_execution_read_view.py','test_p7_complete_runtime_control.py',*ENTRIES.values(),*ACTORS.values()}
    need(source['kind']=='axone_P7_host_operational_source' and source['schema_version']==1 and
        len(source['files'])==len(expected) and {r['name'] for r in source['files']}==expected,'source_roster')
    records={}
    for row in source['files']:
        path=OWN/row['name'];actual=module.record(path)
        need(all(actual[k]==row[k] for k in ('bytes','sha256')) and
            path.read_bytes()==p.git_blob(CACHE,source['root_commit'],row['workspace_path']),'actual_source_git_bytes')
        records[row['name']]=actual
    outer={}
    for entry in ENTRIES.values():
        path=C/entry;need(path.read_bytes()==(OWN/entry).read_bytes(),'actual_outer_entry');outer[entry]=module.record(path)
    capacity,cap=module.capacity_binding(p);policy=module.read(OWN/'protocol.json')
    need((OWN/'protocol.json').read_bytes()==p.git_blob(CACHE/'Bin',source['bin_commit'],source['policy_workspace_path']) and
        policy['kind']=='axone_P7_complete_cpp_control_protocol' and policy['schema_version']==1 and
        policy['resource_profile']==p.PROFILE and policy['capacity_profile']==capacity.PROFILE and
        policy['runtime_execution_allowed'] is True and policy['new_source_tests']==8 and
        policy['automatic_native_retry_allowed'] is False and policy['scientific_P7_admitted'] is False,
        'published_policy')
    old_path=D/'Reviews/p7-input-control460-preflight-02/verification.json'
    old_proof=module.read(old_path);old_owner=module.read(C/'p7-input-control460-preflight-owner-02/result.json')
    need(module.record(old_path)['sha256']=='0753ad4dc9bc6a1f1d1415586ad1d637325d616be175272577366d6b839eed1d' and
        old_proof['source_tests']==dict(tests_run=3,failures=0,errors=0,skipped=0) and old_proof['complete'] is True and
        old_owner['complete'] is True and op.natural(old_owner['owned_job']) and
        old_owner['verification']==module.record(old_path),
        'retained461_qualification_no_replay')
    binding=dict(kind='axone_P7_complete_cpp_input64_operational_binding',schema_version=1,
        root_commit=source['root_commit'],bin_commit=source['bin_commit'],source_descriptor=module.record(OWN/'source.json'),
        policy_record=module.record(OWN/'protocol.json'),actual_source_records=records,actual_phase_entry_records=outer,
        qualified_library=qualified,qualified_input_capacity=cap,resource_profile=copy.deepcopy(p.PROFILE),
        git_history_overlay=op.history_binding(),execution_read_view=op.view_binding(p),artifact465=policy['artifact465'],
        compiled_execution_root=p.ROOT,original_sdk_files_modified=False,automatic_native_retry_allowed=False,
        scientific_P7_admitted=False)
    return module.adapted_library(p),binding


def base_preflight(p):
    import p7_complete_control_runtime as runtime
    module=legacy();base=_BASE(p);guard=base['guard'];policy=copy.deepcopy(base['policy'])
    request=dict(kind='axone_P7_complete_macro_control_request',schema_version=1,
        legacy_request=policy['guard_request'],artifact465=module.read(OWN/'protocol.json')['artifact465'])
    before=runtime.preflight(request,base['io'],legacy_guard=guard)
    frozen=base['old'].source_binding(policy,before,base['io'],base['op'])
    plan=base['op'].plan(before,frozen,policy['python'])
    args=plan['commands']['control']['arguments'];position=args.index('--runtime')+1
    need(Path(args[position])==Path(str(guard.bridge.ARTIFACT_RUNTIME)),'exact_old_runtime_argument')
    args[position]=str(runtime.RUNTIME)
    policy['guard_request']=request
    base.update(guard=runtime.facade(guard),policy=policy,before=before,base_plan=plan)
    return base


def plan_for(binding,base):
    value=_PLAN(binding,base);value['kind']='axone_P7_complete_cpp_operational_plan'
    value['permanent_claim_directory']=str(C/'p7-complete-control466-claims-v1'/value['control_family'])
    import p7_complete_control_runtime as runtime
    args=value['commands']['control']['arguments']
    need(Path(args[args.index('--runtime')+1])==runtime.RUNTIME and
        value['control_counts']==dict(serial=1,parallel=10,scientific_primary_replicates=0),'complete_runtime_exact_1plus10')
    return value


def retained_negative(p):
    module=legacy();result=module.retained_negative(p)
    owner_path=C/'p7-input-control460-control-owner-02/result.json'
    proof_path=D/'Reviews/p7-input-control460-control-02/verification.json'
    owner=module.read(owner_path)
    need(module.record(proof_path)['sha256']=='d059e4781a022a7beb80bff29c1d056e9125396b3e555f3abdf62922b994c646' and
        owner['complete'] is False and owner['finished'] is True and owner['owned_job']['all_processes_closed'] is True and
        owner['owned_job']['descendants_terminated'] is False and owner['owned_job']['returncode']==1,'closed_original461_negative')
    result.update(original461_owner=module.record(owner_path),original461_proof=module.record(proof_path))
    return result


def phase_worker(phase):
    module=legacy();op=module.operations();unused,unused2,out=locations(phase);out.mkdir(exist_ok=False)
    state=dict(phase=phase,complete=False,finished=False,models_executed=False if phase!='control' else None,
        compiler_executed=False,scientific_P7_admitted=False,old_source_suites_repeated=False)
    try:
        op.import_packets();p,binding=source_binding();base=base_preflight(p);plan=plan_for(binding,base)
        state.update(source_binding=binding,plan=plan,original_base_plan=base['base_plan'],
            original_artifact_preflight=base['before'],retained_negative_outcomes=retained_negative(p))
        if phase=='preflight':
            for name in binding['actual_source_records']:ast.parse((OWN/name).read_bytes())
            tests=load('P7_complete466_actual_tests',OWN/'test_p7_complete_runtime_control.py')
            tests.ACTUAL_LIBRARY=p;tests.ACTUAL_BINDING=binding;tests.ACTUAL_BASE=base;tests.ACTUAL_PLAN=plan
            with (out/'source-tests.log').open('x',encoding='utf-8') as stream:
                result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
            counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
            state['source_tests']=counts;need(counts==dict(tests_run=8,failures=0,errors=0,skipped=0),'new_source_cases')
            state['retained461_source_tests']=dict(tests_run=3,failures=0,errors=0,skipped=0)
            op.no_native_started(plan);state['prospective_capacity']=op.prospective_capacity(p,base,plan)
        else:
            op.closed_phase(p,PHASES[PHASES.index(phase)-1],binding,plan)
            if phase=='control':
                controller=p.load_base('controller','P7_complete466_host_observer')
                from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
                deadline=time.monotonic()+172800
                while True:
                    active=controller.compute.blockers(controller.compute.process_inventory());available=memory()['available_physical_bytes']
                    if p.resources_available(available,active_compute=bool(active)):break
                    need(time.monotonic()<deadline,'host_wait_expired')
                    temp=out/'progress.tmp';temp.write_text(json.dumps(dict(phase='waiting_for_host23',native_started=False,
                        available_physical_bytes=available,active_compute=active))+'\n');os.replace(temp,out/'progress.json');time.sleep(2)
                op.no_native_started(plan);state['prospective_capacity']=op.prospective_capacity(p,base,plan)
            claim=Path(plan['permanent_claim_directory']);claim.mkdir(parents=True,exist_ok=True)
            module.save(claim/(phase+'.json'),dict(phase=phase,source_binding=binding,control_family=plan['control_family'],automatic_native_retry_allowed=False))
            if phase in ('control','aggregate'):
                state['actual_child']=op.phase_child(p,phase,plan,out)
                pointer=plan['original_execution_pointer'] if phase=='control' else plan['original_analysis_pointer']
                archived=base['io'].bound(base['io'].reference(pointer));report=base['io'].json(D/archived['attempt_relative']/'result.json')
                need(report['analysis_complete'] is True,'actual_phase_positive_archive');state['original_pointer']=base['io'].reference(pointer)
            else:state['runtime_control_binding']=module.postflight(p,binding,base,plan,out)
        need(base['guard'].preflight(base['policy']['guard_request'],base['io'])==base['before'],'physical_inputs_changed')
        need(source_binding()[1]==binding,'source_changed');state.update(complete=True,physical_inputs_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;module.save(out/'verification.json',state)
    return 0 if state['complete'] else 1


def phase_main(phase):return legacy().operations().phase_main(phase)
def actor_main(role):return legacy().actor_main(role)
