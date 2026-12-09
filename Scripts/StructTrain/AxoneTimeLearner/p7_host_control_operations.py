"""Owned operational admission for the source-qualified P7 host profile455.

The compiled SDK and physical 1+10 algorithm remain frozen. Actual actors,
resource overrides and their source are explicit parts of every new proof.
"""
import copy
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import shutil
import subprocess
import sys
import time
import traceback
import unittest
from types import SimpleNamespace

CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN = CONTROL/'p7-host-control456-source-05'
LIBRARY = CONTROL/'p7-host-control455-source-01'
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e')
VIEW = SDK.parent/'4683d09e-p7read-01'
BASESDK = SDK.parent/'686dbaf1'
SCRIPTS = SDK/'Scripts/StructTrain/AxoneTimeLearner'
GIB = 1024**3
PHASES = ('preflight', 'control', 'aggregate', 'postflight')
LIMITS = {'preflight': (GIB,16,3600), 'control': (26*GIB,64,391000),
          'aggregate': (4*GIB,32,5400), 'postflight': (3*GIB,16,7200)}
TASK_ENTRIES = {'preflight':'prepare-p7-host456-05.py', 'control':'run-p7-host456-05.py',
                'aggregate':'aggregate-p7-host456-05.py', 'postflight':'read-p7-host456-05.py'}
ACTORS = {'controller':'controller-p7-host456.py', 'aggregate':'aggregate-owner-p7-host456.py',
          'reader':'aggregate-reader-p7-host456.py'}
OLD_SOURCE = CONTROL/'p7-recovered-control453-preflight-source-01'
OLD_ROOT = '9a4587ff508381c389b7b69c8fd50655d2aaaac1'
OLD_BIN = '36fce2aa55e5de5447086feee221c21abab0b82c'
OLD_PID = 6028
OLD_FT = '134413177637655970'
OLD_JOB = r'Local\AxoneWorker-5605309a-2eed-48e5-9f1e-7d86ec19c978'
OLD_CONSOLE = dict(pid=13620,creation_filetime='134413177637726568',
                   executable=r'C:\Windows\System32\conhost.exe',bytes=867840,
                   sha256='b02ee54fb2ec69673386d41119ee8ed083a6eab3bfca6aa2155d20ce68ef8963')
LIBRARY_PROOF = DATA/'Reviews/p7-host-profile455-01/verification.json'
LIBRARY_PROOF_SHA = 'c16858bd18f41c903d09d9ca4593a780682862218094ba31d1a0f3901b2929c1'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')


def need(condition, reason):
    if not condition:raise ValueError('P7_host_operations_'+reason)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec);sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def library():
    """Use accepted455 exactly; do not rerun its seven source cases."""
    # Bind the imported library before allowing it to execute any module code.
    import hashlib
    path = LIBRARY/'p7_control_host_profile.py'
    raw = path.read_bytes();need(len(raw)<=1024**2, 'library_bound')
    source = json.loads((LIBRARY/'source.json').read_bytes())
    row = next(r for r in source['files'] if r['name']==path.name)
    need(len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'] and
         source['root_commit']=='76e602cba0729d297b1933c8eb20250585015cba' and
         source['bin_commit']=='6ee4e7d557599cfa7c3c7313e7064c52419ff581', 'accepted_library_source')
    git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    published=subprocess.run([str(git),'-C',str(CONTROL.parent/'nmsdk-axone-timelearner'),'show',
        source['root_commit']+':'+row['workspace_path']],capture_output=True,check=True,timeout=60,creationflags=0x08000000)
    need(published.stdout==raw,'library_bytes_before_import')
    module = load('P7_host_profile_qualified455', path)
    binding = module.packet_binding()
    need(module.record(LIBRARY_PROOF)['sha256']==LIBRARY_PROOF_SHA, 'accepted_library_proof_bytes')
    proof = module.small_json(LIBRARY_PROOF)
    owner = module.small_json(CONTROL/'p7-host-profile455-owner-01/result.json')
    need(natural(owner['owned_job']) and owner['complete'] is True and owner['finished'] is True and
         owner['verification']==module.record(LIBRARY_PROOF) and proof['complete'] is True and
         proof['source_tests']==dict(tests_run=7,failures=0,errors=0,skipped=0) and
         proof['source_binding']==binding and proof['models_executed'] is False and
         proof['compiler_executed'] is False, 'accepted_library_closed_qualification')
    return module, binding


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and
            job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False and
            0<int(job['process_times']['creation_filetime'])<int(job['process_times']['exit_filetime']))


def history_binding():
    store=CONTROL/'p7-history457-objects-01'
    def file_record(path,bound=8*1024**2):
        path=Path(path);need(path.is_file() and not path.is_symlink() and not path.is_junction() and
                             path.stat().st_size<=bound,'history_file_bound')
        with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
        return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)
    def small(path):
        file_record(path,1024**2);return json.loads(Path(path).read_bytes())
    proof_path=DATA/'Reviews/p7-history457-01/verification.json'
    admission_path=store/'history-overlay-admission.json';owner_path=DATA/'Reviews/p7-history457-01/owner.json'
    need(file_record(proof_path)['sha256']=='23b4e33f74cafda041c7fb55471ed3839d5cbb40b2b105e3554932b4cb024466' and
         file_record(admission_path)['sha256']=='9cae5b41822819f9f1bd8a9c914750a26d7bb0d35ec787643ba61070e68ab5d6',
         'accepted_history_proof_bytes')
    proof=small(proof_path);admission=small(admission_path);owner=small(owner_path)
    need(natural(owner) and proof['complete'] is True and proof['finished'] is True and
         proof['all_condition_files']==16740 and proof['models_executed'] is False and
         proof['sdk_files_or_refs_modified'] is False and proof['admission']==file_record(admission_path) and
         admission['original_without_overlay_still_rejected'] is True and
         admission['original_sdk_metadata_before']==admission['original_sdk_metadata_after'], 'closed_history_overlay')
    environment={'GIT_ALTERNATE_OBJECT_DIRECTORIES':os.pathsep.join(str(store/(name+'.git')/'objects') for name in ('root','Bin')),
                 'GIT_SHALLOW_FILE':str(store/'empty-shallow'),'GIT_NO_REPLACE_OBJECTS':'1','GIT_NO_LAZY_FETCH':'1'}
    need(admission['environment']==environment and file_record(store/'empty-shallow')==admission['empty_shallow'] and
         admission['empty_shallow']['bytes']==0,'exact_readonly_history_environment')
    packages=[]
    for row in admission['repositories']:
        bare=Path(row['directory']);need(bare==store/(row['scope']+'.git') and
              not (bare/'objects/info/alternates').exists(),'private_history_object_scope')
        original=file_record(row['pack']['path']);need(original==row['pack'],'original_history_packet_changed')
        files=list((bare/'objects/pack').glob('*'))
        need(len(files)==3 and {path.suffix for path in files}=={'.pack','.idx','.rev'},'exact_private_pack_roster')
        for path in files:
            actual=file_record(path)
            if path.suffix=='.pack':need(all(actual[k]==original[k] for k in ('bytes','sha256')),'imported_history_pack_changed')
            packages.append(actual)
    for value in admission['original_sdk_metadata_after'].values():
        need(file_record(value['shallow']['path'])==value['shallow'],'sdk_shallow_marker_changed')
    return dict(admission=file_record(admission_path),proof=file_record(proof_path),owner=file_record(owner_path),
                environment=environment,private_object_store_files=sorted(packages,key=lambda row:row['path']),
                all_condition_files=16740,sdk_files_or_refs_modified=False)


def view_binding(p):
    folder=DATA/'Reviews/p7-readview458-01';proof_path=folder/'verification.json'
    admission_path=folder/'read-view-admission.json';owner_path=folder/'owner.json'
    need(p.record(proof_path)['sha256']=='cb229c4bd86cf3d6813932c4eba87315b89f519a93a54fb7290c270ce6693944' and
         p.record(admission_path)['sha256']=='2f8bb6d26c76f4f48fe71fdcff6a2200b95495d88698a68dce34495fb2290313',
         'accepted_complete_read_view_bytes')
    proof=p.small_json(proof_path);view=p.small_json(admission_path);owner=p.small_json(owner_path)
    need(natural(owner) and proof['complete'] is True and proof['finished'] is True and
         proof['full_original_native_parent_recheck_passed'] is True and proof['models_executed'] is False and
         proof['admission']==p.record(admission_path) and Path(view['original_source_root'])==SDK and
         Path(view['read_view_root'])==VIEW and view['original_sdk_files_modified'] is False and
         view['original_executable_recompiled'] is False and view['original_files']==48397 and
         view['read_view_files']==48406 and view['all_declared_OWN_sources']==84,'closed_complete_read_view')
    for row in view['additional_original_Git_sources']:
        need(p.record(VIEW/row['workspace_path'])==dict(path=str(VIEW/row['workspace_path']),
            bytes=row['bytes'],sha256=row['sha256']),'additional_original_source_changed')
    return dict(admission=p.record(admission_path),proof=p.record(proof_path),owner=p.record(owner_path),
                original_source_root=str(SDK),execution_read_view_root=str(VIEW),same_eight_repository_identity=True,
                original_files=48397,read_view_files=48406,models_executed=False,compiler_executed=False)


def actual_context(p,binding,context):
    sys.path.insert(0,str(OWN))
    import p7_execution_read_view as projected
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    view=p.small_json(binding['execution_read_view']['admission']['path'])
    return projected.project_context(context,view,current_closure=source_closure(VIEW),
        backend_record=p.record(VIEW/'Scripts/StructTrain/TimeLearner/windows_process.py'),
        supervisor_record=p.record(VIEW/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'))


def source_binding():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060', 'server15_only')
    need(Path(__file__).resolve(strict=True)==OWN/'p7_host_control_operations.py', 'actual_operations_location')
    p, qualified = library();own = p.small_json(OWN/'source.json')
    need(own['kind']=='axone_P7_host_operational_source' and own['schema_version']==1, 'source_descriptor')
    expected = {'p7_host_control_operations.py','test_p7_host_control_operations.py','test_p7_host_waiting_console.py',
                'test_p7_host_history_entry.py','p7_execution_read_view.py','test_p7_execution_read_view.py',
                *ACTORS.values(), *TASK_ENTRIES.values()}
    need(len(own['files'])==len(expected) and {r['name'] for r in own['files']}==expected, 'source_roster')
    records = {}
    for row in own['files']:
        path=OWN/row['name'];actual=p.record(path)
        need(all(actual[k]==row[k] for k in ('bytes','sha256')) and
             path.read_bytes()==p.git_blob(p.CACHE,own['root_commit'],row['workspace_path']), 'actual_source_bytes')
        records[row['name']]=actual
    outer_records={}
    for name in TASK_ENTRIES.values():
        path=CONTROL/name
        need(path.read_bytes()==(OWN/name).read_bytes(),'actual_outer_entry_bytes')
        outer_records[name]=p.record(path)
    policy_path=OWN/'protocol.json';policy=p.small_json(policy_path)
    need(policy_path.read_bytes()==p.git_blob(p.CACHE/'Bin',own['bin_commit'],own['policy_workspace_path']) and
         policy['resource_profile']==p.PROFILE and policy['runtime_execution_allowed'] is True and
         policy['waiting_console']==OLD_CONSOLE and
         policy['history_overlay']==history_binding() and
         policy['execution_read_view']==view_binding(p) and
         policy['automatic_native_retry_allowed'] is False and policy['scientific_P7_admitted'] is False and
         policy['phase_limits']=={name:list(values) for name,values in LIMITS.items()}, 'published_operational_policy')
    return p, dict(kind='axone_P7_host_operational_binding',schema_version=1,
        root_commit=own['root_commit'],bin_commit=own['bin_commit'],source_descriptor=p.record(OWN/'source.json'),
        policy_record=p.record(policy_path),actual_source_records=records,actual_phase_entry_records=outer_records,
        qualified_library=qualified,git_history_overlay=history_binding(),execution_read_view=view_binding(p),
        resource_profile=copy.deepcopy(p.PROFILE),compiled_execution_root=p.ROOT,
        original_sdk_files_modified=False,automatic_native_retry_allowed=False,scientific_P7_admitted=False)


def save(path, value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=1024**2, 'output_bound')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def import_packets():
    import hashlib
    path=OWN/'source.json';need(0<path.stat().st_size<=1024**2,'packet_descriptor_bound')
    own=json.loads(path.read_bytes());need(own['kind']=='axone_P7_host_operational_source','packet_kind')
    git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    for row in own['packs']:
        need(row['repository_path'] in ('','Bin') and Path(row['name']).name==row['name'],'packet_scope')
        packet=OWN/row['name'];need(0<packet.stat().st_size<=1024**2,'packet_bound')
        need(packet.stat().st_size==row['bytes'] and hashlib.sha256(packet.read_bytes()).hexdigest()==row['sha256'],'packet_bytes')
        with packet.open('rb') as stream:
            value=subprocess.run([str(git),'-C',str(CONTROL.parent/'nmsdk-axone-timelearner'/row['repository_path']),
                'index-pack','--stdin'],stdin=stream,capture_output=True,timeout=120,creationflags=0x08000000)
        need(value.returncode==0,'packet_import')


def locations(phase):
    need(phase in PHASES,'known_phase');stem='p7-host-control456-'+phase
    return CONTROL/(stem+'-owner-05'),CONTROL/(stem+'-job-05'),DATA/'Reviews'/(stem+'-05')


def base_preflight(p):
    """Fresh physical425 checks and closed453 predecessor, with no suite replay."""
    own=p.small_json(OLD_SOURCE/'source.json')
    need(own['root_commit']==OLD_ROOT and own['bin_commit']==OLD_BIN, 'retained453_source')
    for row in own['files']:
        path=OLD_SOURCE/row['name'];actual=p.record(path)
        need(all(actual[k]==row[k] for k in ('bytes','sha256')) and
             path.read_bytes()==p.git_blob(p.CACHE,OLD_ROOT,row['workspace_path']), 'retained453_source_bytes')
    old=load('P7_retained453_operations_entry',OLD_SOURCE/'p7_recovered_control_operational_entry.py')
    old_dir,old_source,policy,execution=old.declaration('preflight',CONTROL/'prepare-recovered-p7-control453.py')
    op,guard,io=old.imports(old_dir,execution)
    policy['_policy_record']=p.record(old_dir/'protocol.json');policy['_policy_record'].pop('path')
    retained=old.qualifications(policy,old_dir,io,guard,'control')
    before=guard.preflight(policy['guard_request'],io)
    frozen=old.source_binding(policy,before,io,op);base_plan=op.plan(before,frozen,policy['python'])
    recipe={};closed=old.previous('control',policy,base_plan,before,io,op,recipe)
    need(closed['complete'] is True and retained['source_tests']['tests_run']==2 and
         retained['retained_source_tests']['tests_run']==10, 'closed_preflight453_without_replay')
    return dict(old=old,op=op,guard=guard,io=io,policy=policy,before=before,base_plan=base_plan,
                retained_preflight=closed,retained_source_tests=retained,predecessor_recipe=recipe)


def plan_for(binding, base):
    value=copy.deepcopy(base['base_plan'])
    value['kind']='axone_P7_host_profile_operational_plan'
    value['host_operational_binding']=copy.deepcopy(binding)
    value['base_command_entries']={name:row['entry'] for name,row in value['commands'].items()}
    for phase,role in (('control','controller'),('aggregate','aggregate')):
        spec=value['commands'][phase];path=OWN/ACTORS[role]
        spec['entry']=str(path);spec['entry_reference']=copy.deepcopy(binding['actual_source_records'][path.name])
        position=spec['arguments'].index('--source-root')+1
        need(Path(spec['arguments'][position])==SDK,'original_source_argument')
        spec['arguments'][position]=str(VIEW)
    value['execution_read_view']=copy.deepcopy(binding['execution_read_view'])
    value['permanent_claim_directory']=str(CONTROL/'p7-host-control456-claims-v1'/value['control_family'])
    return value


def unstarted_paths(plan):
    family=plan['control_family'];rows=[]
    for suffix in ('s0', *('p'+str(i) for i in range(10))):
        for root in ('Runtime','NativeChecks','Seals'):rows.append(DATA/root/(family+'-'+suffix+'-01'))
    for suffix in ('execution-01','aggregate-01'):
        for root in ('Experiments','Seals'):rows.append(DATA/root/(family+'-'+suffix))
    rows += [DATA/'Reviews/p7-recovered-control453-control-01/frozen-child',
             CONTROL/'p7-recovered-control453-claims-v1'/family/'control.json']
    return rows


def no_native_started(plan):
    need(all(not path.exists() for path in unstarted_paths(plan)), 'control_already_started_no_retry')


def prospective_capacity(p,base,plan):
    """Check real handoff and aggregate capacity before superseding the wait."""
    controller=p.load_base('controller','P7_host456_prospective_capacity')
    args=plan['commands']['control']['arguments']
    fields={args[i][2:].replace('-','_'):args[i+1] for i in range(0,len(args),2)}
    for key in ('source_root','data_root','runtime','cache'):fields[key]=Path(fields[key])
    x=controller.context(SimpleNamespace(**fields))
    controller.compute.ready(x.data,x.handoff,x.seal)
    controller.c.recheck(x.source,x.data,x.recipe,x.condition,controller.c.PREFIX+'serial_0',x.seal)
    ids=controller.names(p.ROOT,x.condition['id'])
    runtime_bytes=sum(row['bytes'] for row in base['before']['context']['runtime_inventory'].values())
    rows=controller.allocation_requests(ids,x.condition['id'],p.ROOT,runtime_bytes)
    amount=sum(row['amount'] for row in rows)
    with x.pool.transaction() as db:quantities=x.pool.quantities(db)
    available=quantities['capacity_bytes']-quantities['reserved_bytes']-quantities['committed_bytes']
    free=shutil.disk_usage(DATA).free
    need(available>=amount and free>=64*GIB+amount,'prospective_real_aggregate_capacity')
    return dict(requested_bytes=amount,available_quantity_bytes=available,available_disk_bytes=free,
                minimum_free_disk_bytes=64*GIB,allocations=len(rows),reserved_by_this_check=False)


def waiting_identity_valid(identity, current, job_name, members, progress, limits, console):
    need(identity['pid']==OLD_PID and identity['creation_filetime']==OLD_FT and
         identity['job_name']==job_name==OLD_JOB and current=={k:identity[k] for k in ('executable','creation_filetime')} and
         len(members)==2 and set(members)=={OLD_PID,OLD_CONSOLE['pid']} and
         console['pid']==OLD_CONSOLE['pid'] and console['running'] is True and
         console['identity']=={k:OLD_CONSOLE[k] for k in ('executable','creation_filetime')} and
         console['executable_record']==dict(path=OLD_CONSOLE['executable'],bytes=OLD_CONSOLE['bytes'],sha256=OLD_CONSOLE['sha256']) and
         progress['phase']=='waiting_for_observed_host_use' and
         progress['native_started'] is False and progress['active_processes']==[] and
         limits['memory_bytes']==26*GIB and limits['maximum_processes']==64, 'exact_waiting453_kernel_scope')


def inspect_waiting(p, plan, callback=None):
    """Retain exact process and Job handles across inspection and optional stop."""
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
    open_process=kernel.OpenProcess;open_process.restype=api.W.HANDLE
    open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD]
    open_job=kernel.OpenJobObjectW;open_job.restype=api.W.HANDLE
    open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
    identity=p.small_json(CONTROL/'p7-recovered-control453-control-job-01/owned-process.json')
    process=open_process(0x1000|0x100000,False,OLD_PID);api.check(process)
    job=None;console_handle=None
    try:
        job=open_job(0x0004|0x0008,False,OLD_JOB);api.check(job)
        need(api.running(process), 'waiting453_handle_already_signaled')
        no_native_started(plan)
        progress=p.small_json(DATA/'Reviews/p7-recovered-control453-control-01/progress.json')
        # A short CIM inventory child may be present between two wait polls.
        # Do not terminate it or accept it as an attested console helper.
        deadline=time.monotonic()+15
        while True:
            members=api.pids(job)
            if len(members)==2 and set(members)=={OLD_PID,OLD_CONSOLE['pid']}:break
            no_native_started(plan)
            need(time.monotonic()<deadline,'waiting453_extra_processes_not_closed')
            time.sleep(.05)
        console_handle=open_process(0x1000|0x100000,False,OLD_CONSOLE['pid']);api.check(console_handle)
        console=dict(pid=OLD_CONSOLE['pid'],running=api.running(console_handle),identity=api.identity(console_handle),
                     executable_record=p.record(Path(OLD_CONSOLE['executable'])))
        current=api.identity(process);limits=api.limits(job)
        waiting_identity_valid(identity,current,OLD_JOB,members,progress,limits,console)
        evidence=dict(identity=identity,current_kernel_identity=current,job_name=OLD_JOB,
            kernel_members=members,limits=limits,progress=progress,unstarted_paths=[str(x) for x in unstarted_paths(plan)],
            original_request=p.record(CONTROL/'p7-recovered-control453-control-job-01/request.json'),
            actual_retained_process_and_job_handles=True,attested_private_console=console)
        if callback is not None:
            no_native_started(plan)
            waiting_identity_valid(identity,api.identity(process),OLD_JOB,api.pids(job),
                p.small_json(DATA/'Reviews/p7-recovered-control453-control-01/progress.json'),api.limits(job),
                dict(pid=OLD_CONSOLE['pid'],running=api.running(console_handle),identity=api.identity(console_handle),
                     executable_record=p.record(Path(OLD_CONSOLE['executable']))))
            callback(api,job,process,evidence)
        return evidence
    finally:
        if console_handle:api.close(console_handle)
        if job:api.close(job)
        api.close(process)


def supersede_waiting(p, plan, out):
    def stop(api,job,process,evidence):
        save(out/'waiting453-before-explicit-supersession.json',evidence)
        api.check(api.terminate_job(job,0xC000013A))
        deadline=time.monotonic()+30
        while api.running(process) or api.pids(job):
            need(time.monotonic()<deadline,'superseded453_closure_timeout');time.sleep(.1)
    observed=inspect_waiting(p,plan,stop)
    owner_path=CONTROL/'p7-recovered-control453-control-owner-01/result.json'
    deadline=time.monotonic()+60
    while not owner_path.is_file():
        need(time.monotonic()<deadline,'superseded453_original_owner_pending');time.sleep(.25)
    owner=p.small_json(owner_path)
    need(owner['finished'] is True and owner['complete'] is False and
         owner['owned_job']['all_processes_closed'] is True and
         owner['owned_job']['process_times']['creation_filetime']==OLD_FT and
         owner['owned_job']['job_name']==OLD_JOB, 'original453_negative_preserved')
    no_native_started(plan)
    result=dict(complete=True,reason='explicit_resource_profile_supersedes_unstarted_wait',
        observed=observed,original_negative_owner=p.record(owner_path),old_native_started=False,
        external_termination_recorded=True,foreign_processes_touched=False)
    save(out/'waiting453-supersession.json',result)
    return result


def closed_phase(p, phase, binding, plan):
    owner_dir,job_dir,out=locations(phase);owner=p.small_json(owner_dir/'result.json')
    proof_path=out/'verification.json';proof=p.small_json(proof_path)
    need(owner['complete'] is True and owner['finished'] is True and natural(owner['owned_job']) and
         owner['verification']==p.record(proof_path) and proof['complete'] is True and proof['finished'] is True and
         proof['phase']==phase and proof['source_binding']==binding and proof['plan']==plan, 'closed_owned_phase')
    identity=p.small_json(job_dir/'owned-process.json');request=p.small_json(job_dir/'request.json')
    memory,processes,wall=LIMITS[phase];entry=p.record(CONTROL/TASK_ENTRIES[phase])
    need(request['entry']==dict(path=entry['path'],size=entry['bytes'],sha256=entry['sha256']) and
         request['arguments']==['--worker'] and request['working_directory']==str(job_dir) and
         (request['memory_bytes'],request['maximum_processes'],request['maximum_wall_seconds'])==(memory,processes,wall) and
         identity['job_name']==request['job_name']==owner['owned_job']['job_name'] and
         identity['creation_filetime']==owner['owned_job']['process_times']['creation_filetime'], 'closed_phase_actual_request')
    return proof


def actual_entry(entry,memory,processes,wall):
    path=Path(entry)
    if path in {SCRIPTS/'run_robustness_control_controller.py',VIEW/'Scripts/StructTrain/AxoneTimeLearner/run_robustness_control_controller.py'}:
        need((memory,processes,wall)==(22*GIB,64,216000),'actual_controller_budget')
        return OWN/ACTORS['controller']
    if path in {SCRIPTS/'Analyze-Server15RobustnessControlAggregate.py',VIEW/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15RobustnessControlAggregate.py'}:
        need((memory,processes,wall)==(2*GIB,8,3600),'actual_reader_budget')
        return OWN/ACTORS['reader']
    return path


def actual_reader(p,binding):
    reader=p.load_base('reader','robustness_control_aggregate')
    base_owned,base_group,base_read=reader.owned,reader.group_capture,reader.readback
    def owned(folder,entry,memory,processes,wall,original_folder=None):
        return base_owned(folder,actual_entry(entry,memory,processes,wall),memory,processes,wall,original_folder)
    def group_capture(execution,report,source):
        manifest,directory,mapping=base_group(execution,report,source)
        original=Path(reader.c.b.h.read(execution/'group-capture.json')['directory'])
        need(str(original/'capability.json') in mapping,'retained_group_capability')
        p.check_group_capability(reader.c.b.h.read(mapping[str(original/'capability.json')]),manifest)
        return manifest,directory,mapping
    def readback(data,pointer,seal,*,archive_only=False):
        result=base_read(data,pointer,seal,archive_only=archive_only)
        archived=reader.c.b.h.verified_pointer(data,pointer,seal,False)
        execution=reader.c.b.h.member(data,archived['attempt_relative'])
        need(p.small_json(execution/'host-resource-profile.json')==binding,'sealed_actual_operational_source')
        result['base_producer_sha256']=result['producer_sha256']
        result['producer_sha256']=p.record(OWN/ACTORS['reader'])['sha256']
        result['host_resource_profile']=copy.deepcopy(binding)
        need(source_binding()[1]==binding,'source_changed_during_readback')
        return result
    reader.owned,reader.group_capture,reader.readback=owned,group_capture,readback
    return reader


def resource_admission(p,binding):
    actual_reader(p,binding)
    module=p.load_base('admission','P7_host456_resource_admission')
    need(module.aggregate is sys.modules['robustness_control_aggregate'],'actual_reader_import')
    import ast
    import p7_execution_read_view as projected
    tree,_=p.transformed('admission',(SCRIPTS/'robustness_group_admission.py').read_bytes())
    tree=projected.source_view_admission_tree(tree,VIEW)
    function=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='verify_control')
    module.ACTUAL_READ_VIEW_ROOT=VIEW
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[])),module.__file__,'exec'),module.__dict__)
    original=module.verify_control
    def verify_control(*args,**kwargs):
        value=original(*args,**kwargs)
        value['host_resource_profile']=copy.deepcopy(binding)
        return value
    module.verify_control=verify_control
    return module


def actor_context(p,binding):
    sys.path[:0]=[str(OWN),str(SDK),str(SCRIPTS)]
    before=closed_phase(p,'preflight',binding,plan_for(binding,base_preflight(p)))
    return before['plan']


def require_self(p,folder,entry,budget):
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
    current=kernel.GetCurrentProcess;current.restype=api.W.HANDLE;current.argtypes=[]
    identity=p.small_json(folder/'owned-process.json');request=p.small_json(folder/'request.json')
    actual=p.record(entry)
    need(identity['pid']==os.getpid() and api.identity(current())=={k:identity[k] for k in ('executable','creation_filetime')} and
         request['job_name']==identity['job_name'] and request['entry']==dict(path=actual['path'],size=actual['bytes'],sha256=actual['sha256']) and
         (request['memory_bytes'],request['maximum_processes'],request['maximum_wall_seconds'])==budget,
         'actual_actor_kernel_entry_and_budget')
    open_job=kernel.OpenJobObjectW;open_job.restype=api.W.HANDLE
    open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
    handle=open_job(0x0004,False,identity['job_name']);api.check(handle)
    try:
        member=api.W.BOOL();api.check(api.in_job(current(),handle,C.byref(member)))
        limits=api.limits(handle)
        need(bool(member.value) and limits['memory_bytes']==budget[0] and
             limits['maximum_processes']==budget[1], 'actual_actor_kernel_job_limits')
    finally:api.close(handle)


def actor_main(role):
    configure_environment()
    p,binding=source_binding()
    need(role in ACTORS and Path(sys.argv[0]).resolve(strict=True)==OWN/ACTORS[role],'actual_actor_path')
    sys.path[:0]=[str(OWN),str(SDK),str(SCRIPTS)]
    if sys.argv[1:]==['--source-role-probe']:
        need(role=='controller','probe_role');print(json.dumps(dict(source_role_probe=True,models_executed=False)))
        return 0
    plan=actor_context(p,binding)
    need((Path(plan['permanent_claim_directory'])/'control.json').is_file(),'explicit_control_claim')
    canceled=p.small_json(locations('control')[2]/'waiting453-supersession.json')
    need(canceled['complete'] is True and canceled['old_native_started'] is False,'old_wait_closed_before_new_actor')
    if role=='controller':
        folder=(DATA/'Experiments'/(plan['control_family']+'-execution-01')/'controller-owner'
                if '--worker-request' in sys.argv else locations('control')[2]/'actual-child')
        budget=(22*GIB,64,216000) if '--worker-request' in sys.argv else (24*GIB,64,216600)
        require_self(p,folder,OWN/ACTORS[role],budget)
        module=p.load_base(role,'P7_host456_controller');module.PROFILE_CONTROLLER_ENTRY=str(OWN/ACTORS[role])
        stop,seal_attempt=module.stop_reason,module.seal_attempt
        def guarded_stop(*args,**kwargs):
            from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
            return stop(*args,**kwargs) or p.memory_stop_reason(memory()['available_physical_bytes'])
        def seal_profile(seal,data,output,kind):
            need(source_binding()[1]==binding,'actual_actor_changed_before_seal')
            save(output/'host-resource-profile.json',binding)
            return seal_attempt(seal,data,output,kind)
        module.stop_reason,module.seal_attempt=guarded_stop,seal_profile
    elif role=='reader':
        folder=DATA/'Experiments'/(plan['control_family']+'-aggregate-01')/'owned-reader'
        require_self(p,folder,OWN/ACTORS[role],(2*GIB,8,3600))
        module=actual_reader(p,binding)
    else:
        require_self(p,locations('aggregate')[2]/'actual-child',OWN/ACTORS[role],(3*GIB,16,3900))
        actual_reader(p,binding);module=p.load_base(role,'P7_host456_aggregate_owner')
        module.PROFILE_READER_ENTRY=str(OWN/ACTORS['reader'])
        need(module.reader is sys.modules['robustness_control_aggregate'],'actual_owner_reader_import')
    return module.main()


def phase_child(p,phase,plan,out):
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    spec=plan['commands'][phase];folder=out/'actual-child'
    with OwnedWorker(python=Path(spec['python']['path']),entry=Path(spec['entry']),arguments=spec['arguments'],output=folder,
                     memory_bytes=spec['memory_bytes'],maximum_processes=spec['maximum_processes'],maximum_wall_seconds=spec['maximum_wall_seconds']) as owned:
        while True:
            value=owned.poll()
            if value is not None:break
            time.sleep(1)
    need(natural(value),'actual_phase_child_natural_closure')
    request=p.small_json(folder/'request.json');identity=p.small_json(folder/'owned-process.json')
    entry=p.record(Path(spec['entry']))
    need(request['entry']==dict(path=entry['path'],size=entry['bytes'],sha256=entry['sha256']) and
         request['arguments']==spec['arguments'] and all(request[k]==spec[k] for k in
            ('memory_bytes','maximum_processes','maximum_wall_seconds')) and
         identity['creation_filetime']==value['process_times']['creation_filetime'] and
         identity['job_name']==request['job_name']==value['job_name'], 'actual_child_request')
    return value


def phase_worker(phase):
    owner_dir,job_dir,out=locations(phase);out.mkdir(exist_ok=False)
    state=dict(phase=phase,complete=False,finished=False,compiler_executed=False,
               models_executed=False if phase!='control' else None,scientific_P7_admitted=False)
    try:
        import_packets()
        p,binding=source_binding();base=base_preflight(p);plan=plan_for(binding,base)
        state.update(source_binding=binding,preflight=base['before'],plan=plan,
                     retained453_source_qualification=base['retained_source_tests'],old_suites_repeated=False)
        if phase=='preflight':
            import ast
            for name in binding['actual_source_records']:ast.parse((OWN/name).read_bytes())
            previous=p.small_json(DATA/'Reviews/p7-host-control456-preflight-02/verification.json')
            previous_owner=p.small_json(CONTROL/'p7-host-control456-preflight-owner-02/result.json')
            need(p.record(DATA/'Reviews/p7-host-control456-preflight-02/verification.json')['sha256']==
                 '6c911e4fd4b8fd244864c842d45ddacc03aac81c66a229bf9982f5791805c16a' and
                 previous['complete'] is False and previous['source_tests']==dict(tests_run=4,failures=0,errors=0,skipped=0) and
                 previous_owner['complete'] is False and previous_owner['owned_job']['all_processes_closed'] is True and
                 previous_owner['owned_job']['descendants_terminated'] is False,'retained_four_tests_original_failure')
            state['retained_operational_source_tests']=previous['source_tests']
            console_proof=DATA/'Reviews/p7-host-control456-preflight-03/verification.json'
            need(p.record(console_proof)['sha256']=='c58dbf6e82f7345e45f14047927e58876bf36322075373c7b94c5cea1ad8920d',
                 'retained_console_tests_proof_bytes')
            prior=p.small_json(console_proof)
            need(prior['complete'] is False and prior['source_tests']==dict(tests_run=3,failures=0,errors=0,skipped=0) and
                 prior['models_executed'] is False and prior['waiting453_observed']['identity']['creation_filetime']==OLD_FT,
                 'retained_three_console_tests_before_metadata_failure')
            state['retained_console_source_tests']=prior['source_tests']
            state['read_only_history_overlay']=history_binding()
            history_case=DATA/'Reviews/p7-host-control456-preflight-04/verification.json'
            need(p.record(history_case)['sha256']=='7843ff80aa3e0315291b3da5033c729697186c3fbceeea98efd890ec2a559252' and
                 p.small_json(history_case)['source_tests']==dict(tests_run=1,failures=0,errors=0,skipped=0),
                 'retained_one_actual_history_entry_case')
            state['retained_history_entry_source_tests']=dict(tests_run=1,failures=0,errors=0,skipped=0)
            sys.path.insert(0,str(OWN));tests=load('P7_host456_readview_tests',OWN/'test_p7_execution_read_view.py')
            tests.ACTUAL_BASE_CONTEXT=base['before']['context'];tests.ACTUAL_BINDING=binding
            suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
            with (out/'new-source-tests.log').open('x',encoding='utf-8') as stream:
                result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
            counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
            state['source_tests']=counts;need(counts==dict(tests_run=3,failures=0,errors=0,skipped=0),'new_source_tests')
            state['waiting453_observed']=inspect_waiting(p,plan)
            state['prospective_capacity']=prospective_capacity(p,base,plan)
        else:
            previous=PHASES[PHASES.index(phase)-1];closed_phase(p,previous,binding,plan)
            if phase=='control':
                controller=p.load_base('controller','P7_host456_wait_observer')
                from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
                deadline=time.monotonic()+172800
                while True:
                    active=controller.compute.blockers(controller.compute.process_inventory())
                    available=memory()['available_physical_bytes']
                    if p.resources_available(available,active_compute=bool(active)):break
                    need(time.monotonic()<deadline,'host_wait_expired_before_new_native')
                    target=out/'progress.json';temp=out/'progress.tmp'
                    temp.write_text(json.dumps(dict(phase='waiting_for_host23',native_started=False,
                                                    available_physical_bytes=available,active_compute=active))+'\n')
                    os.replace(temp,target);time.sleep(2)
                state['prospective_capacity']=prospective_capacity(p,base,plan)
                state['waiting453_supersession']=supersede_waiting(p,plan,out)
                no_native_started(plan)
            claim=Path(plan['permanent_claim_directory']);claim.mkdir(parents=True,exist_ok=True)
            need(claim.resolve(strict=True)==claim,'claim_path_alias')
            save(claim/(phase+'.json'),dict(phase=phase,source_binding=binding,control_family=plan['control_family'],automatic_native_retry_allowed=False))
            if phase in ('control','aggregate'):
                state['actual_child']=phase_child(p,phase,plan,out)
                pointer=plan['original_execution_pointer'] if phase=='control' else plan['original_analysis_pointer']
                value=base['io'].bound(base['io'].reference(pointer));report=base['io'].json(DATA/value['attempt_relative']/'result.json')
                need(report['analysis_complete'] is True,'actual_phase_positive_archive')
                state['original_pointer']=base['io'].reference(pointer)
            else:
                admission=resource_admission(p,binding)
                seal=load('P7_host456_postflight_sealer',SCRIPTS/'Seal-Server15Attempt.py')
                admitted=[]
                def fresh(data,execution):
                    value=admission.verify_control(data,VIEW,p.ROOT,seal,Path(plan['original_analysis_pointer']),execution)
                    need(value['runtime_execution_authorized'] is True and value['host_resource_profile']==binding,'full_resource_control_admission')
                    admitted.append(value)
                    ptr=base['io'].bound(value['control_analysis_pointer'])
                    return base['io'].json(DATA/ptr['attempt_relative']/'analysis/result.json')
                projected=actual_context(p,binding,base['before']['context'])
                bridge=base['guard'].bridge;original_capture=bridge.captured_files
                def actual_capture(context,*args,**kwargs):
                    need(context==base['before']['context'],'original_artifact_context_before_projection')
                    return original_capture(projected,*args,**kwargs)
                bridge.captured_files=actual_capture
                try:
                    final=base['guard'].postflight(base['policy']['guard_request'],base['before'],
                        base['io'].reference(plan['original_execution_pointer']),base['io'],aggregate_readback=fresh)
                finally:bridge.captured_files=original_capture
                need(len(admitted)==1,'one_fresh_full_readback')
                final.update(host_resource_profile=binding,resource_aware_control_admission=admitted[0],
                             execution_read_view_context=projected,original_compiled_source_root=str(SDK),
                             compiled_execution_root=p.ROOT,scientific_P7_admitted=False)
                save(out/'runtime-control-binding.json',final)
                state['runtime_control_binding']=p.record(out/'runtime-control-binding.json')
        need(base['guard'].preflight(base['policy']['guard_request'],base['io'])==base['before'],'physical_inputs_changed')
        need(source_binding()[1]==binding,'operational_source_changed')
        state.update(complete=True,physical_inputs_unchanged=True,original_sdk_files_modified=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'verification.json',state)
    return 0 if state['complete'] else 1


def phase_main(phase):
    sys.dont_write_bytecode=True
    configure_environment()
    need(phase in PHASES and Path(sys.argv[0]).resolve(strict=True)==CONTROL/TASK_ENTRIES[phase],'actual_phase_entry')
    if sys.argv[1:]==['--worker']:return phase_worker(phase)
    need(not sys.argv[1:],'phase_arguments')
    sys.path.insert(0,str(BASESDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    owner_dir,job_dir,out=locations(phase);owner_dir.mkdir(exist_ok=False)
    state=dict(phase=phase,complete=False,finished=False,scientific_P7_admitted=False)
    try:
        memory,processes,wall=LIMITS[phase]
        with OwnedWorker(python=sys.executable,entry=Path(sys.argv[0]),arguments=['--worker'],output=job_dir,
                         memory_bytes=memory,maximum_processes=processes,maximum_wall_seconds=wall) as job:
            closed=job.wait()
        state['owned_job']=closed
        if (out/'verification.json').is_file():
            p,_=library();proof=p.small_json(out/'verification.json')
            state['verification']=p.record(out/'verification.json')
            state['complete']=proof['complete'] is True and natural(closed)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(owner_dir/'result.json',state)
    return 0 if state['complete'] else 1


def configure_environment():
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',
                      PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    os.environ.update(history_binding()['environment'])
