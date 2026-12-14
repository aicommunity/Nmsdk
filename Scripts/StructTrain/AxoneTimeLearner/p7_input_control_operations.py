"""Owned P7 control using qualified input64, explicit entries and frozen codegen."""
import ast
import copy
import ctypes as Ctypes
import hashlib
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
OWN=C/'p7-input-control460-source-02'
BASE=C/'p7-host-control456-source-05'
CAP=C/'p7-input459-source-01'
VIEW=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e-p7read-01')
SDK=VIEW.parent/'4683d09e'
CACHE=C.parent/'nmsdk-axone-timelearner'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
GIB=1024**3
PHASES=('preflight','control','aggregate','postflight')
ENTRIES={phase:name+'-p7-input460-02.py' for phase,name in
         (('preflight','prepare'),('control','run'),('aggregate','aggregate'),('postflight','read'))}
ACTORS={role:role.replace('_','-')+'-p7-input460.py' for role in
        ('controller','aggregate','reader','slot','gate','case_reader')}
ACTORS['aggregate']='aggregate-p7-input460-actor.py'
_OP=None


def need(condition,reason):
    if not condition:raise ValueError('P7_input_control_'+reason)


def record(path,bound=1024**2):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and path.stat().st_size<=bound,'regular_bounded_file')
    raw=path.read_bytes();return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):record(path);return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=1024**2,'output_bound')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def git_blob(repo,commit,name):
    value=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(value.returncode==0 and 0<len(value.stdout)<=1024**2,'published_source')
    return value.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def operations():
    global _OP
    if _OP is None:
        path=BASE/'p7_host_control_operations.py'
        need(path.read_bytes()==git_blob(CACHE,'eba67189d880ff2669fb4763df52fc33d853660b',
                                        'Scripts/StructTrain/AxoneTimeLearner/'+path.name),'retained_operations_source')
        op=load('P7_input460_retained_operations',path)
        op.OWN=OWN;op.TASK_ENTRIES=ENTRIES;op.ACTORS=ACTORS
        op.locations=locations;op.source_binding=source_binding;op.plan_for=plan_for
        op.actual_entry=actual_entry;op.phase_worker=phase_worker
        _OP=op
    return _OP


def locations(phase):
    need(phase in PHASES,'known_phase');stem='p7-input-control460-'+phase
    return C/(stem+'-owner-02'),C/(stem+'-job-02'),D/'Reviews'/(stem+'-02')


def capacity_binding(p):
    proof_path=D/'Reviews/p7-input459-01/verification.json';owner_path=proof_path.with_name('owner.json')
    need(record(proof_path)['sha256']=='a34aac58218839b48400375d02d98a1718e7c3727be45b414f6ec8dd16547bd9',
         'accepted_capacity_proof_bytes')
    proof=read(proof_path);owner=read(owner_path);source=read(CAP/'source.json')
    need(operations().natural(owner) and proof['complete'] is True and proof['finished'] is True and
         proof['source_tests']==dict(tests_run=11,failures=0,errors=0,skipped=0) and
         proof['models_executed'] is False and proof['compiler_executed'] is False and
         source['root_commit']=='de2951205ff4ed67d60c9d478dcf94abb7a89cd4' and
         source['bin_commit']=='0731e04e3d285087aa4b31526693a1425ac51638','closed_capacity_qualification')
    rows={}
    for row in source['files']:
        path=CAP/row['name'];actual=record(path)
        need(all(actual[key]==row[key] for key in ('bytes','sha256')) and
             path.read_bytes()==p.git_blob(CACHE,source['root_commit'],row['workspace_path']),'qualified_capacity_source')
        rows[row['name']]=actual
    sys.path[:0]=[str(CAP),str(OWN),str(VIEW),str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
    import p7_input_bundle_capacity as capacity
    need(Path(capacity.__file__).resolve(strict=True)==CAP/'p7_input_bundle_capacity.py' and
         proof['capacity_profile']==capacity.PROFILE,'actual_capacity_module')
    return capacity,dict(proof=record(proof_path),owner=record(owner_path),source=rows,
                         source_descriptor=record(CAP/'source.json'),profile=copy.deepcopy(capacity.PROFILE))


def adapted_library(p):
    import p7_input_execution_adapter as adapter
    original=p.load_base
    def base(role,name):
        module=original(role,name)
        if role=='controller':
            tree,_=p.transformed(role,(p.SCRIPTS/p.BASE[role][0]).read_bytes())
            tree=adapter.route_controller(tree)
            module.PROFILE_SLOT_ENTRY=str(OWN/ACTORS['slot'])
            module.PROFILE_CASE_READER_ENTRY=str(OWN/ACTORS['case_reader'])
            exec(compile(tree,module.__file__,'exec'),module.__dict__)
            old_names=module.names
            module.names=lambda root,condition:adapter.project_names(old_names(root,condition),root,condition)
            module.PROFILE_CONTROLLER_ENTRY=str(OWN/ACTORS['controller'])
            sys.modules['run_robustness_control_controller']=module
        elif role=='aggregate':module.PROFILE_READER_ENTRY=str(OWN/ACTORS['reader'])
        return module
    p.load_base=base;return p


def source_binding():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    need(Path(__file__).resolve(strict=True)==OWN/'p7_input_control_operations.py','actual_operations_path')
    op=operations();p,qualified=op.library();source=read(OWN/'source.json')
    expected={'p7_input_control_operations.py','p7_input_execution_adapter.py','test_p7_input_execution_scope.py',
              'p7_execution_read_view.py',*ENTRIES.values(),*ACTORS.values()}
    need(source['kind']=='axone_P7_host_operational_source' and source['schema_version']==1 and
         len(source['files'])==len(expected) and {r['name'] for r in source['files']}==expected,'source_roster')
    records={}
    for row in source['files']:
        path=OWN/row['name'];actual=record(path)
        need(all(actual[key]==row[key] for key in ('bytes','sha256')) and
             path.read_bytes()==p.git_blob(CACHE,source['root_commit'],row['workspace_path']),'actual_source_bytes')
        records[row['name']]=actual
    outer={}
    for entry in ENTRIES.values():
        path=C/entry;need(path.read_bytes()==(OWN/entry).read_bytes(),'actual_outer_entry');outer[entry]=record(path)
    capacity,cap=capacity_binding(p);policy=read(OWN/'protocol.json')
    need((OWN/'protocol.json').read_bytes()==p.git_blob(CACHE/'Bin',source['bin_commit'],source['policy_workspace_path']) and
         policy['resource_profile']==p.PROFILE and policy['capacity_profile']==capacity.PROFILE and
         policy['runtime_execution_allowed'] is True and policy['new_source_tests']==3 and
         policy['retained460_source_tests']==8 and
         policy['automatic_native_retry_allowed'] is False and policy['scientific_P7_admitted'] is False,
         'published_operational_policy')
    binding=dict(kind='axone_P7_input64_operational_binding',schema_version=1,
        root_commit=source['root_commit'],bin_commit=source['bin_commit'],source_descriptor=record(OWN/'source.json'),
        policy_record=record(OWN/'protocol.json'),actual_source_records=records,actual_phase_entry_records=outer,
        qualified_library=qualified,qualified_input_capacity=cap,resource_profile=copy.deepcopy(p.PROFILE),
        git_history_overlay=op.history_binding(),execution_read_view=op.view_binding(p),
        compiled_execution_root=p.ROOT,original_sdk_files_modified=False,automatic_native_retry_allowed=False,
        scientific_P7_admitted=False)
    return adapted_library(p),binding


def plan_for(binding,base):
    import p7_input_execution_adapter as adapter
    plan=copy.deepcopy(base['base_plan']);old=plan['control_family'];new=adapter.family(plan['execution_root'],plan['controlled_condition_id'])
    plan.update(kind='axone_P7_input64_operational_plan',control_family=new,original_control_family=old,
                host_operational_binding=copy.deepcopy(binding),execution_read_view=copy.deepcopy(binding['execution_read_view']))
    for key in ('original_execution_pointer','original_analysis_pointer'):
        path=Path(plan[key]);need(path.parent.name.startswith(old+'-'),'old_pointer_scope')
        plan[key]=str(path.parent.parent/(new+path.parent.name[len(old):])/path.name)
    for phase,role in (('control','controller'),('aggregate','aggregate')):
        spec=plan['commands'][phase];path=OWN/ACTORS[role]
        spec['entry']=str(path);spec['entry_reference']=copy.deepcopy(binding['actual_source_records'][path.name])
        i=spec['arguments'].index('--source-root')+1;need(Path(spec['arguments'][i])==SDK,'old_source_argument')
        spec['arguments'][i]=str(VIEW)
        if phase=='aggregate':
            i=spec['arguments'].index('--execution-pointer')+1;spec['arguments'][i]=plan['original_execution_pointer']
    plan['permanent_claim_directory']=str(C/'p7-input-control461-claims-v1'/new)
    return plan


def actual_entry(entry,memory,processes,wall):
    path=Path(entry)
    for name,role,budget in (
        ('run_robustness_control_controller.py','controller',(22*GIB,64,216000)),
        ('Analyze-Server15RobustnessControlAggregate.py','reader',(2*GIB,8,3600)),
        ('run_robustness_control_slot.py','slot',(2*GIB,16,86700)),
        ('Analyze-Server15RobustnessWindowControl.py','case_reader',(2*GIB,8,3600))):
        if path in {root/'Scripts/StructTrain/AxoneTimeLearner'/name for root in (SDK,VIEW)}:
            need((memory,processes,wall)==budget,'actual_entry_budget_'+role);return OWN/ACTORS[role]
    return path


def retained_negative(p):
    proof=read(D/'Reviews/p7-input459-01/verification.json')
    for row in proof['retained_control05'].values():need(record(row['path'])==row,'retained_negative_changed')
    need(proof['original_control05_natural_error_preserved'] is True and proof['old453_external_stop_preserved'] is True,
         'separate_original_negative_outcomes')
    result=copy.deepcopy(proof['retained_control05'])
    previous=D/'Reviews/p7-input-control460-preflight-01/verification.json'
    need(record(previous)['sha256']=='7f5a5385ba0870b35662a90678653c945603f4defcf9688de9af3a79e9ab3eb7' and
         read(previous)['source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0),
         'retained_eight_source_cases')
    old_owner=read(C/'p7-input-control460-control-owner-01/result.json')
    old_proof=D/'Reviews/p7-input-control460-control-01/verification.json'
    need(record(old_proof)['sha256']=='035b350474799fda5f2eabff0ed87165b545ee7310f0c6b011cf5c3b95e179b6' and
         old_owner['complete'] is False and old_owner['finished'] is True and
         old_owner['owned_job']['all_processes_closed'] is True and old_owner['owned_job']['descendants_terminated'] is False and
         old_owner['owned_job']['returncode']==1,'retained_control460_original_negative')
    result['input460_original_negative_owner']=record(C/'p7-input-control460-control-owner-01/result.json')
    result['input460_original_negative_proof']=record(old_proof)
    return result


def current_plan(p,binding):
    out=locations('preflight')[2];proof=read(out/'verification.json');plan=proof['plan']
    operations().closed_phase(p,'preflight',binding,plan)
    import p7_input_execution_adapter as adapter
    need(plan==plan_for(binding,dict(base_plan=proof['original_base_plan'])) and
         plan['control_family']==adapter.family(plan['execution_root'],plan['controlled_condition_id']),
         'independent_closed_preflight_plan')
    return plan


def base_actor(role,adapter):
    name,oid=adapter.BASE[role];path=VIEW/'Scripts/StructTrain/AxoneTimeLearner'/name
    raw=adapter.checked(role,path.read_bytes());tree=adapter.route_slot(raw) if role=='slot' else ast.parse(raw)
    spec=importlib.util.spec_from_file_location('P7_input460_base_'+role,path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    module.PROFILE_GATE_ENTRY=OWN/ACTORS['gate']
    exec(compile(tree,str(path),'exec'),module.__dict__);return module


def gate_parent(p):
    """The Python gate is a child in the actual slot Job, not its root worker."""
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();kernel=Ctypes.WinDLL('kernel32',use_last_error=True);folder=Path.cwd()
    identity=read(folder/'owned-process.json');request=read(folder/'request.json')
    entry=record(OWN/ACTORS['slot'])
    need(request['job_name']==identity['job_name'] and request['entry']==dict(path=entry['path'],size=entry['bytes'],sha256=entry['sha256']) and
         (request['memory_bytes'],request['maximum_processes'],request['maximum_wall_seconds'])==(2*GIB,16,86700),
         'gate_actual_parent_slot_request')
    current=kernel.GetCurrentProcess;current.restype=api.W.HANDLE;current.argtypes=[]
    open_job=kernel.OpenJobObjectW;open_job.restype=api.W.HANDLE;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
    handle=open_job(0x0004,False,identity['job_name']);api.check(handle)
    try:
        member=api.W.BOOL();api.check(api.in_job(current(),handle,Ctypes.byref(member)))
        limits=api.limits(handle)
        need(bool(member.value) and limits['memory_bytes']==2*GIB and limits['maximum_processes']==16 and
             os.getpid() in api.pids(handle),'gate_current_parent_job_membership')
        return dict(pid=os.getpid(),identity=api.identity(current()),slot_identity=identity,
                    slot_request_record=record(folder/'request.json'),slot_job_membership_observed=True,
                    loaded_native_files_captured_by_this_wrapper=False)
    finally:api.close(handle)


def input_receipts(binding,capacity,parent=None):
    def create_receipt(rows,destination,declaration):
        need(parent is not None,'gate_only_bundle_creation')
        save(destination.parent/'input-capacity-profile.json',dict(kind='axone_P7_actual_input_capacity',schema_version=1,
            operational_binding=binding,actual_gate_entry=record(OWN/ACTORS['gate']),
            unchanged_base_supervisor=record(VIEW/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'),
            actual_parent_slot=parent,declaration_scope=capacity.declaration_scope(rows),bundle=declaration,
            models_executed_by_bundle_adapter=False,compiled_runtime_identity_modified=False))
    def verify_receipt(gate):
        value=read(gate/'input-capacity-profile.json');bundle=gate/'external-inputs.bundle.json'
        record(bundle,64*1024**2);packed=json.loads(bundle.read_bytes());rows=[m['declaration'] for m in packed['members']]
        need(value['kind']=='axone_P7_actual_input_capacity' and value['schema_version']==1 and
             value['operational_binding']==binding and value['actual_gate_entry']==record(OWN/ACTORS['gate']) and
             value['unchanged_base_supervisor']==record(VIEW/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py') and
             value['declaration_scope']==capacity.declaration_scope(rows) and
             value['bundle']==dict(name='exact_input_bundle',**record(bundle,64*1024**2)) and
             value['actual_parent_slot']['slot_job_membership_observed'] is True and
             value['models_executed_by_bundle_adapter'] is False and value['compiled_runtime_identity_modified'] is False,
             'independent_actual_input_capacity_binding')
    return create_receipt,verify_receipt


def exact_gate_scope(plan):
    import p7_input_execution_adapter as adapter
    need(plan['control_family']==adapter.family(plan['execution_root'],plan['controlled_condition_id']),
         'exact_profile_family')
    targets={D/'NativeChecks'/(plan['control_family']+'-'+suffix+'-01')
             for suffix in ('s0',*('p'+str(i) for i in range(10)))}
    return lambda gate:Path(gate).resolve()==gate and gate in targets


def actor_main(role):
    op=operations();op.configure_environment();p,binding=source_binding()
    need(role in ACTORS and Path(sys.argv[0]).resolve(strict=True)==OWN/ACTORS[role],'actual_actor_path')
    import p7_input_execution_adapter as adapter
    capacity,_=capacity_binding(p);raw=(VIEW/'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py').read_bytes()
    if sys.argv[1:]==['--source-role-probe']:
        with adapter.installed_bundle(capacity,raw) as installed:
            print(json.dumps(dict(role=role,actual_entry=str(OWN/ACTORS[role]),maximum_members=installed.MAXIMUM_MEMBERS,
                                  models_executed=False,compiler_executed=False)))
        return 0
    plan=current_plan(p,binding)
    need((Path(plan['permanent_claim_directory'])/'control.json').is_file(),'explicit_new_control_claim')
    parent=None
    if role=='gate':parent=gate_parent(p)
    else:
        if role=='controller':
            worker='--worker-request' in sys.argv
            folder=D/'Experiments'/(plan['control_family']+'-execution-01')/'controller-owner' if worker else locations('control')[2]/'actual-child'
            budget=(22*GIB,64,216000) if worker else (24*GIB,64,216600)
        elif role=='aggregate':folder=locations('aggregate')[2]/'actual-child';budget=(3*GIB,16,3900)
        elif role=='reader':folder=D/'Experiments'/(plan['control_family']+'-aggregate-01')/'owned-reader';budget=(2*GIB,8,3600)
        else:folder=Path.cwd();budget=(2*GIB,16,86700) if role=='slot' else (2*GIB,8,3600)
        op.require_self(p,folder,OWN/ACTORS[role],budget)
    create_receipt,verify_receipt=input_receipts(binding,capacity,parent)
    with adapter.installed_bundle(capacity,raw,create_receipt=create_receipt if role=='gate' else None,
                                  verify_receipt=verify_receipt,profile_scope=exact_gate_scope(plan)):
        controller=p.load_base('controller','run_robustness_control_controller')
        if role=='controller':
            module=controller;old_stop,old_seal=module.stop_reason,module.seal_attempt
            def stop(*args,**kwargs):
                from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
                return old_stop(*args,**kwargs) or p.memory_stop_reason(memory()['available_physical_bytes'])
            def seal(sealer,data,output,kind):
                need(source_binding()[1]==binding,'source_before_execution_seal')
                save(output/'host-resource-profile.json',binding);return old_seal(sealer,data,output,kind)
            module.stop_reason,module.seal_attempt=stop,seal
        elif role in ('reader','aggregate'):
            module=op.actual_reader(p,binding)
            if role=='aggregate':
                module=p.load_base('aggregate','P7_input460_aggregate_owner')
                need(module.reader is sys.modules['robustness_control_aggregate'],'actual_aggregate_reader_import')
        else:module=base_actor(role,adapter)
        return module.main()


def phase_worker(phase):
    op=operations();owner_dir,job_dir,out=locations(phase);out.mkdir(exist_ok=False)
    state=dict(phase=phase,complete=False,finished=False,models_executed=False if phase!='control' else None,
               compiler_executed=False,scientific_P7_admitted=False,old_source_suites_repeated=False)
    try:
        op.import_packets();p,binding=source_binding();base=op.base_preflight(p);plan=plan_for(binding,base)
        state.update(source_binding=binding,plan=plan,original_base_plan=base['base_plan'],
                     original_artifact_preflight=base['before'],retained_negative_outcomes=retained_negative(p))
        if phase=='preflight':
            for name in binding['actual_source_records']:ast.parse((OWN/name).read_bytes())
            tests=load('P7_input461_actual_tests',OWN/'test_p7_input_execution_scope.py')
            tests.ACTUAL_LIBRARY=p;tests.ACTUAL_BINDING=binding;tests.ACTUAL_ARTIFACT_BEFORE=base['before'];tests.OUTPUT_ROOT=out
            suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
            with (out/'source-tests.log').open('x',encoding='utf-8') as stream:
                result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
            counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
            state['source_tests']=counts;need(counts==dict(tests_run=3,failures=0,errors=0,skipped=0),'new_source_cases')
            state['retained460_source_tests']=dict(tests_run=8,failures=0,errors=0,skipped=0)
            op.no_native_started(plan);state['prospective_capacity']=op.prospective_capacity(p,base,plan)
        else:
            op.closed_phase(p,PHASES[PHASES.index(phase)-1],binding,plan)
            if phase=='control':
                controller=p.load_base('controller','P7_input460_host_observer')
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
            save(claim/(phase+'.json'),dict(phase=phase,source_binding=binding,control_family=plan['control_family'],automatic_native_retry_allowed=False))
            if phase in ('control','aggregate'):
                state['actual_child']=op.phase_child(p,phase,plan,out)
                pointer=plan['original_execution_pointer'] if phase=='control' else plan['original_analysis_pointer']
                archived=base['io'].bound(base['io'].reference(pointer));report=base['io'].json(D/archived['attempt_relative']/'result.json')
                need(report['analysis_complete'] is True,'actual_phase_positive_archive');state['original_pointer']=base['io'].reference(pointer)
            else:
                state['runtime_control_binding']=postflight(p,binding,base,plan,out)
        need(base['guard'].preflight(base['policy']['guard_request'],base['io'])==base['before'],'physical_inputs_changed')
        need(source_binding()[1]==binding,'operational_source_changed');state.update(complete=True,physical_inputs_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'verification.json',state)
    return 0 if state['complete'] else 1


def postflight(p,binding,base,plan,out):
    import p7_input_execution_adapter as adapter
    op=operations();capacity,_=capacity_binding(p)
    raw=(VIEW/'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py').read_bytes()
    _,verify_receipt=input_receipts(binding,capacity)
    with adapter.installed_bundle(capacity,raw,verify_receipt=verify_receipt,profile_scope=exact_gate_scope(plan)):
        p.load_base('controller','run_robustness_control_controller')
        admission=op.resource_admission(p,binding)
        sealer=load('P7_input460_postflight_sealer',op.SCRIPTS/'Seal-Server15Attempt.py')
        admitted=[]
        def fresh(data,execution):
            value=admission.verify_control(data,VIEW,p.ROOT,sealer,Path(plan['original_analysis_pointer']),execution)
            need(value['runtime_execution_authorized'] is True and value['host_resource_profile']==binding,'full_input64_control_admission')
            admitted.append(value);ptr=base['io'].bound(value['control_analysis_pointer'])
            return base['io'].json(D/ptr['attempt_relative']/'analysis/result.json')
        projected=op.actual_context(p,binding,base['before']['context']);guard=base['guard'];bridge=guard.bridge
        old_preflight,old_capture=guard.preflight,bridge.captured_files
        def projected_preflight(*args,**kwargs):return adapter.project_preflight(old_preflight(*args,**kwargs))
        def actual_capture(context,*args,**kwargs):
            need(context==base['before']['context'],'original_artifact_context_before_projection')
            return old_capture(projected,*args,**kwargs)
        guard.preflight,bridge.captured_files=projected_preflight,actual_capture
        try:final=guard.postflight(base['policy']['guard_request'],adapter.project_preflight(base['before']),
                                  base['io'].reference(plan['original_execution_pointer']),base['io'],aggregate_readback=fresh)
        finally:guard.preflight,bridge.captured_files=old_preflight,old_capture
        need(len(admitted)==1,'one_fresh_complete_readback')
        final.update(host_resource_profile=binding,resource_aware_control_admission=admitted[0],
                     original_preflight_control_family=base['before']['control_family'],actual_control_family=plan['control_family'],
                     execution_read_view_context=projected,scientific_P7_admitted=False)
        save(out/'runtime-control-binding.json',final);return record(out/'runtime-control-binding.json')


def phase_main(phase):return operations().phase_main(phase)
