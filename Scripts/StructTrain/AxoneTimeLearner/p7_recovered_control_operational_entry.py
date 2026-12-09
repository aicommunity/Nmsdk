"""Four separately owned phases around the unchanged full-P7 1+10 tools.

Actual registration needs published closed411/412/425/426 references and real
execution-SDK producer records. Qualification must not invoke main().
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace
import socket
import subprocess
import sys
import time
import traceback
import unittest

C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
BASE=C.parent/'nmsdk-axone-sdks/686dbaf1'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
ENTRY={'preflight':'prepare-recovered-p7-control453.py','control':'run-recovered-p7-control453.py',
       'aggregate':'aggregate-recovered-p7-control453.py','postflight':'read-recovered-p7-control453.py'}
LIMITS={'preflight':(1024**3,16,3600),'control':(26*1024**3,64,391000),
        'aggregate':(4*1024**3,32,5400),'postflight':(3*1024**3,16,7200)}
TREES={'Scripts/StructTrain/AxoneTimeLearner':'56eabfdfa6e783e172d514bd23e579268942c138',
       'Scripts/StructTrain/TimeLearner':'157a8b40b502ad46a979c2006601d86af0692eaf'}


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2
    raw=path.read_bytes();assert len(raw)<=1024**2
    def pairs(rows):
        value={}
        for key,item in rows:
            assert key not in value;value[key]=item
        return value
    def invalid(value):raise ValueError('nonfinite_json')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)


def save(path,value):
    raw=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    assert len(raw)<=1024**2
    with Path(path).open('xb') as stream:stream.write(raw)


def git(repository,*arguments):
    result=subprocess.run([str(GIT),'-C',str(repository),*arguments],capture_output=True,timeout=120,creationflags=0x08000000)
    assert result.returncode==0,result.stderr.decode(errors='replace')
    assert len(result.stdout)<=1024**2
    return result.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module)
    return module


def locations(phase):
    stem='p7-recovered-control453-'+phase
    return C/(stem+'-source-01'),C/(stem+'-owner-01'),C/(stem+'-job-01'),D/'Reviews'/(stem+'-01')


def declaration(phase,entry):
    own_dir,unused,unused2,unused3=locations(phase);own=read(own_dir/'source.json')
    assert phase in ENTRY and Path(entry)==C/ENTRY[phase] and record(entry)==own['entry_record']
    for package in own['packs']:
        assert package['repository_path'] in ('','Bin') and Path(package['name']).name==package['name']
        path=own_dir/package['name'];assert record(path)=={key:package[key] for key in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
    assert Path(entry).read_bytes()==git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        assert Path(row['name']).name==row['name']
        path=own_dir/row['name'];assert record(path)=={key:row[key] for key in ('bytes','sha256')}
        assert path.read_bytes()==git(CACHE,'show',own['root_commit']+':'+row['workspace_path'])
    assert record(own_dir/'protocol.json')==own['policy_record']
    assert (own_dir/'protocol.json').read_bytes()==git(CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    policy=read(own_dir/'protocol.json')
    assert policy['kind']=='axone_recovered_P7_control_operational_protocol' and policy['schema_version']==1
    assert policy['source_only'] is False and policy['runtime_execution_allowed'] is True
    assert policy['automatic_native_retry_allowed'] is False and policy['scientific_P7_admitted'] is False
    execution=Path(policy['execution_source_root'])
    assert len(policy['execution_root'])==40 and all(c in '0123456789abcdef' for c in policy['execution_root'])
    assert execution==C.parent/'nmsdk-axone-sdks'/policy['execution_root'][:8]
    assert git(execution,'rev-parse','HEAD').decode().strip()==policy['execution_root']
    assert Path(git(execution,'rev-parse','--show-toplevel').decode().strip())==execution
    assert git(execution,'status','--porcelain','--untracked-files=all','--ignore-submodules=none').strip()==b''
    # Validate the selected package before importing any of its Python modules.
    assert policy['frozen_script_trees']==TREES
    for scope,oid in TREES.items():
        assert git(execution,'rev-parse','HEAD:'+scope).decode().strip()==oid
    return own_dir,own,policy,execution


def imports(own_dir,execution):
    sys.path[:0]=[str(own_dir),str(execution),str(execution/'Scripts/StructTrain/AxoneTimeLearner')]
    for name in ('closed_p7_projection','p7_common_corpus','full_bound_p7_build','full_bound_p7_artifacts',
                 'p7_recovered_control_runtime_bridge','p7_recovered_control_runtime_guard','p7_recovered_control_operational'):
        load(name,own_dir/(name+'.py'))
    import p7_recovered_control_operational as op
    import p7_recovered_control_runtime_guard as guard
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    class Evidence(guard.PhysicalEvidence):
        def reference(self,path):
            self.regular(path);row=file_record(Path(path))
            return dict(path=row['path'],bytes=row['size'],sha256=row['sha256'])
    return op,guard,Evidence()


def qualifications(policy,own_dir,io,guard,phase):
    assert policy['expected_retained_tests']==10 and policy['new_budget_tests']==2
    for name,expected in (('guard425',22),('caller426',21)):
        q=policy['qualifications'][name];owner=io.bound(q['owner']);proof=io.bound(q['proof'])
        assert owner['complete'] and owner['finished'] and guard.natural(owner['owned_job'])
        assert owner['verification']==q['proof'] and proof['complete'] and proof['finished']
        assert proof.get('qualified_test_cases',proof['source_tests']['tests_run'])==expected
        assert proof['models_executed'] is False and proof['compiler_executed'] is False
        if name=='caller426':assert proof['source_tests']==dict(tests_run=21,failures=0,errors=0,skipped=0)
    if phase=='preflight':
        unstarted=io.bound(policy['unstarted_control_owner'])
        assert unstarted['finished'] and not unstarted['complete'] and 'owned_job' not in unstarted
        assert unstarted['error'].rstrip().endswith('RuntimeError: owned_worker_process_limit')
        assert not (C/'p7-recovered-control452-control-job-01').exists()
        prior=policy['retained_preflight'];prior_owner=io.bound(prior['owner']);prior_proof=io.bound(prior['proof'])
        assert prior_owner['complete'] and prior_owner['finished'] and guard.natural(prior_owner['owned_job'])
        assert prior_owner['verification']==prior['proof'] and prior_proof['complete'] and prior_proof['finished']
        assert prior_proof['source_qualification']==dict(source_tests=dict(tests_run=10,failures=0,errors=0,skipped=0),old_source_suites_repeated=False)
        prior_source=io.bound(prior['source'])
        assert prior_source['root_commit']=='6b918603f679917efb9f5a4a604d738410374231'
        for name in ('p7_recovered_control_runtime_guard.py','p7_recovered_control_runtime_bridge.py','test_p7_recovered_control.py'):
            old=next(row for row in prior_source['files'] if row['name']==name)
            assert record(own_dir/name)=={key:old[key] for key in ('bytes','sha256')}
        os.environ['AXONE_P7_RECOVERED_POLICY']=str(own_dir/'protocol.json')
        tests=load('targeted_supported_P7_budgets',own_dir/'test_p7_control_supported_budget.py')
        suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
        out=locations(phase)[3]
        with (out/'new-source-tests.log').open('x',encoding='utf-8') as stream:
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        save(out/'source-test-counts.json',counts)
        assert counts==dict(tests_run=2,failures=0,errors=0,skipped=0)
        return dict(source_tests=counts,retained_source_tests=prior_proof['source_qualification']['source_tests'],old_source_suites_repeated=False)
    paths=locations('preflight');owner=io.json(paths[1]/'result.json');proof=io.bound(owner['verification'])
    assert owner['complete'] and owner['finished'] and guard.natural(owner['owned_job']) and proof['complete'] and proof['finished']
    assert proof['source_qualification']==dict(source_tests=dict(tests_run=2,failures=0,errors=0,skipped=0),
        retained_source_tests=dict(tests_run=10,failures=0,errors=0,skipped=0),old_source_suites_repeated=False)
    assert proof['policy_record']==policy['_policy_record']
    return proof['source_qualification']


def source_binding(policy,before,io,op):
    root=Path(before['context']['source_root'])
    def raw(ref):
        io.hash_bound(ref);return Path(ref['path']).read_bytes()
    return op.check_source(before,policy['frozen_producers'],actual_bytes=raw,
        frozen_blob=lambda path:git(CACHE,'show',op.FROZEN_ROOT+':'+path),
        tree=lambda path:git(root,'rev-parse','HEAD:'+path).decode().strip())


def previous(phase,policy,plan,before,io,op,recipe):
    order=op.PHASES;prior=order[order.index(phase)-1]
    paths=op.phase_paths(prior);owner_ref=io.reference(paths['owner']);owner=io.bound(owner_ref)
    proof_ref=owner['verification'];proof=io.bound(proof_ref)
    assert PureWindowsPath(proof_ref['path'])==PureWindowsPath(paths['output'])/'verification.json'
    job=Path(paths['job']);identity_ref=io.reference(job/'owned-process.json');request_ref=io.reference(job/'request.json')
    identity=io.bound(identity_ref);request=io.bound(request_ref)
    result=op.closed_phase(prior,owner,proof,identity,request,entry=policy['entry_records'][prior],python=policy['python'])
    assert proof['policy_record']==policy['_policy_record'] and proof['plan']==plan and proof['preflight']==before
    recipe.update(previous_owner=owner_ref,previous_proof=proof_ref,previous_identity=identity_ref,previous_request=request_ref)
    return result


def claim(plan,phase,policy):
    parent=Path(plan['permanent_claim_directory'])
    assert parent.parent==C/'p7-recovered-control453-claims-v1'
    parent.mkdir(parents=True,exist_ok=True)
    assert parent.resolve(strict=True)==parent and not parent.is_symlink() and not parent.is_junction()
    path=parent/(phase+'.json')
    raw=(json.dumps(dict(phase=phase,control_family=plan['control_family'],policy_record=policy['_policy_record'],
                        automatic_native_retry_allowed=False),sort_keys=True)+'\n').encode()
    with path.open('xb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return dict(path=str(path),**record(path))


def run_child(plan,phase,out,op):
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    import shutil
    spec=plan['commands'][phase];folder=out/'frozen-child'
    with OwnedWorker(python=Path(spec['python']['path']),entry=Path(spec['entry']),arguments=spec['arguments'],output=folder,
        memory_bytes=spec['memory_bytes'],maximum_processes=spec['maximum_processes'],maximum_wall_seconds=spec['maximum_wall_seconds']) as owned:
        while True:
            total=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
            stop=total>=124*1024**2 or shutil.disk_usage(C).free<4*1024**3 or shutil.disk_usage(D).free<64*1024**3
            result=owned.cancel() if stop else owned.poll()
            if result is not None:break
            time.sleep(1.)
    assert not stop,'owned_phase_metadata_or_disk_stop'
    op.child_job(plan,phase,result,read(folder/'owned-process.json'),read(folder/'request.json'))
    return result


def wait_control_host(plan,out,op):
    """Wait only for observed host use/memory; invalid handoff fails immediately."""
    source=Path(plan['source_binding']['producers']['run_robustness_control_controller.py']['physical_reference']['path'])
    controller=load('P7_bound426_frozen_controller',source)
    from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
    deadline=time.monotonic()+172800
    while True:
        rows=controller.compute.process_inventory();active=controller.compute.blockers(rows);available=memory()['available_physical_bytes']
        if not active and available>=26*1024**3:break
        assert time.monotonic()<deadline,'no_control_started_host_wait_expired'
        raw=(json.dumps(dict(phase='waiting_for_observed_host_use',active_processes=active,
            available_physical_bytes=available,native_started=False),sort_keys=True)+'\n').encode()
        assert len(raw)<=16384
        temp=out/'progress.tmp';temp.write_bytes(raw);os.replace(temp,out/'progress.json')
        time.sleep(2.)
    args=plan['commands']['control']['arguments']
    fields={args[i][2:].replace('-','_'):args[i+1] for i in range(0,len(args),2)}
    for name in ('source_root','data_root','runtime','cache'):fields[name]=Path(fields[name])
    context=controller.context(SimpleNamespace(**fields))
    controller.compute.ready(context.data,context.handoff,context.seal)
    controller.c.recheck(context.source,context.data,context.recipe,context.condition,controller.c.PREFIX+'serial_0',context.seal)


def worker(phase,entry):
    unused,unused2,unused3,out=locations(phase);out.mkdir(exist_ok=False)
    state=dict(phase=phase,complete=False,models_executed=False if phase!='control' else None,
        compiler_executed=False,scientific_P7_admitted=False,model_calculate_called_by_wrapper=False)
    try:
        own_dir,own,policy,execution=declaration(phase,entry)
        op,guard,io=imports(own_dir,execution)
        assert policy['frozen_script_trees']==op.TREES and policy['phase_limits']=={name:list(value) for name,value in op.LIMITS.items()}
        policy['_policy_record']=dict(path=str(own_dir/'protocol.json'),**record(own_dir/'protocol.json'))
        # All phases share exact policy bytes; their physical source-folder paths differ.
        policy['_policy_record'].pop('path')
        state['source_qualification']=qualifications(policy,own_dir,io,guard,phase)
        for name,ref in policy['entry_records'].items():
            assert name in ENTRY and Path(ref['path'])==C/ENTRY[name];io.hash_bound(ref)
        io.hash_bound(policy['python'])
        before=guard.preflight(policy['guard_request'],io)
        assert before['context']['source_root']==str(execution) and before['context']['execution_root']==policy['execution_root']
        frozen=source_binding(policy,before,io,op);plan=op.plan(before,frozen,policy['python'])
        state.update(preflight=before,plan=plan,policy_record=policy['_policy_record'],producer_root=own['root_commit'])
        recipe=dict(guard_request=policy['guard_request'],policy=policy['_policy_record'])
        if phase!='preflight':state['previous_phase']=previous(phase,policy,plan,before,io,op,recipe)
        if phase in ('control','aggregate'):
            if phase=='control':
                wait_control_host(plan,out,op)
                family=plan['control_family']
                for case in guard.bridge.CASES:
                    suffix='s0' if case=='serial_0' else 'p'+case.split('_')[1]
                    name=family+'-'+suffix+'-01'
                    for root in ('Runtime','NativeChecks','Seals'):assert not (D/root/name).exists(),'no_control_retry'
                for suffix in ('execution-01','aggregate-01'):
                    assert not (D/'Experiments'/(family+'-'+suffix)).exists() and not (D/'Seals'/(family+'-'+suffix)).exists()
            else:io.bound(io.reference(plan['original_execution_pointer']))
            state['permanent_claim']=claim(plan,phase,policy)
            state['frozen_child']=run_child(plan,phase,out,op)
            pointer=io.bound(io.reference(plan['original_execution_pointer'] if phase=='control' else plan['original_analysis_pointer']))
            report=io.json(D/pointer['attempt_relative']/'result.json')
            assert report['analysis_complete'] is True
            if phase=='control':assert report['native_controls_complete'] is True and report['cases_complete']==11
            else:assert report['independent_group_audit_complete'] is True and report['actual_native_cases']==11
            state['original_pointer']=io.reference(plan['original_execution_pointer'] if phase=='control' else plan['original_analysis_pointer'])
        elif phase=='postflight':
            group=load('P7_bound426_frozen_group_admission',execution/(op.SCRIPTS+'robustness_group_admission.py'))
            seal=load('P7_bound426_frozen_sealer',execution/(op.SCRIPTS+'Seal-Server15Attempt.py'))
            def verify(data,source,root,analysis,original_execution):
                return group.verify_control(Path(data),Path(source),root,seal,Path(analysis),Path(original_execution))
            result=op.after_owned_aggregate(policy['guard_request'],before,plan,io,verify_control=verify)
            save(out/'runtime-control-binding.json',result)
            state['runtime_control_binding']=dict(path=str(out/'runtime-control-binding.json'),**record(out/'runtime-control-binding.json'))
        assert guard.preflight(policy['guard_request'],io)==before
        assert source_binding(policy,before,io,op)==frozen
        save(out/'input-recipe.json',recipe)
        state.update(complete=True,physical_inputs_unchanged=True,original_frozen_scripts_modified=False,
            automatic_native_retry_allowed=False,full_P7_accepted=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'verification.json',state)
    return 0 if state['complete'] else 1


def main(phase,entry):
    assert socket.gethostname().upper()=='AQUA3060' and phase in ENTRY
    sys.dont_write_bytecode=True
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    if sys.argv[1:]==['--worker']:return worker(phase,entry)
    assert not sys.argv[1:]
    own_dir,owner_dir,job_dir,out=locations(phase)
    own=read(own_dir/'source.json');assert record(entry)==own['entry_record']
    # The parent only owns the bounded child; full declaration/readback is inside it.
    sys.path.insert(0,str(BASE))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    owner_dir.mkdir(exist_ok=False)
    state=dict(phase=phase,complete=False,scientific_P7_admitted=False)
    try:
        memory,processes,wall=LIMITS[phase]
        with OwnedWorker(python=sys.executable,entry=Path(entry),arguments=['--worker'],output=job_dir,
            memory_bytes=memory,maximum_processes=processes,maximum_wall_seconds=wall) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (out/'verification.json').is_file():
            state['verification']=dict(path=str(out/'verification.json'),**record(out/'verification.json'))
            proof=read(out/'verification.json')
            state['complete']=proof['complete'] is True and job['execution']=='completed' and job['validity']=='valid' and \
                job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(owner_dir/'result.json',state)
    return 0 if state['complete'] else 1
