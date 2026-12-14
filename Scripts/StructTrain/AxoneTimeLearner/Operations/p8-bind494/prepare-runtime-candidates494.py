"""Publish seven runtime candidates bound to actual491/493; no Native/model."""
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-bind494-source-01'
OUT=D/'Reviews/p8-runtime-candidates494-01'
JOB=C/'p8-bind494-job-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
SOURCE_BIN='0e1e6a700ec7088427101063e55c757a59687312'
INPUT_BIN='8f985b17b6e245e4f4950912d67cc1666a1abd7e'
OLD_INPUTS=D/'Reviews/p8-private-cases488-01/inputs/Bin'
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_bind494_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=digest)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'one_file_bound')
    with Path(path).open('xb') as stream:stream.write(raw)
    return record(path)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_bind494_source' and len(own['files'])==9,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_runtime_candidate494_preparation',schema_version=1,source_bin_commit=SOURCE_BIN,input_bin_commit=INPUT_BIN,
        cases=7,source_tests=12,generated_files=9,maximum_generated_bytes=8*MIB,planned_first_TrainCal_reserved_bytes=8*GIB,
        aggregate_first_seven_TrainCal_reserved_bytes=56*GIB,compiler_allowed=False,native_allowed=False,models_allowed=False,
        reservations_allowed=False,full_P8_accepted=False,P7_results_required=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    # Read accepted491/493 lifecycle through its immutable, already used caller.
    entry=C/'p8-symmetric493-source-01/run-symmetric-native493.py'
    need(entry.read_bytes()==blob('9ef96f3613628b77903cb2b032f0034e4c5f8661',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-symmetric493/run-symmetric-native493.py'),'immutable493_body')
    retained=load('P8_bind494_retained493',entry);_,_,lifecycle,old=retained.declaration();retained.artifact_ready(lifecycle)
    need(natural(read(D/'Reviews/p8-private-cases488-01/owner.json')) and read(D/'Reviews/p8-private-cases488-01/verification.json')['complete'] is True,'retained488_not_repeated')
    return own,p,retained,lifecycle,old


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_executed=False,
        reservations_created=False,full_P8_accepted=False)
    try:
        own,p,retained,lifecycle,old=declaration();sys.path.insert(0,str(OWN))
        for name in ('p8_common_input_panels','p8_training_input_bindings','p8_joint_calibration','p8_independent_evaluation','p8_private_scientific_case'):
            load(name,OWN/(name+'.py'))
        binder=load('p8_scientific_runtime_binding',OWN/'p8_scientific_runtime_binding.py')
        inputs=read(D/'Reviews/p8-private-cases488-01/input-inventory.json')
        need(len(inputs)==62 and all(record(OLD_INPUTS/name)==value for name,value in inputs.items()),'all62_retained_input_records')
        def input_bytes(name):
            need(name in inputs,'declared_input_only');raw=(OLD_INPUTS/name).read_bytes()
            need(len(raw)==inputs[name]['bytes'] and hashlib.sha256(raw).hexdigest()==inputs[name]['sha256'],'retained_input_changed');return raw
        inventory=binder.training.read(blob(SOURCE_BIN,binder.source_case.BASE+'index.json',CACHE/'Bin'))
        need(inventory['cases']==7 and inventory['runtime_execution_allowed'] is False,'published_source_index')
        (OUT/'sources').mkdir();sources=[];values=[];protected={}
        for row in inventory['inputs'][:7]:
            name=row['workspace_path'];raw=blob(SOURCE_BIN,name,CACHE/'Bin')
            need(len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],'published_source_case_bytes')
            path=OUT/'sources'/Path(name).name;path.write_bytes(raw);sources.append(ref(path));protected[str(path)]=record(path)
            value=binder.training.read(raw);binder.source_case.validate(value,input_bytes);values.append(value)
        need([v['id'] for v in values]==[binder.source_case.identifier(*f) for f in binder.source_case.FIRST_COHORT],'exact_prespecified_first_seven')
        reference=values[0]['training_binding']['physical_and_algorithm_parameters']['receiver_reference'];relative=Path(reference['archive_relative'])
        need(not relative.is_absolute() and '..' not in relative.parts,'receiver_reference_path')
        archive=D/relative;need(record(archive)['sha256']==reference['archive_sha256'],'actual_full_P5_archive')
        authority=dict(kind='axone_p8_actual491493_runtime_binding',schema_version=1,producer_root=own['root_commit'],
            runtime_manifest=ref(retained.ARTIFACT/'runtime.json'),artifact_proof=ref(retained.ARTIFACT/'verification.json'),artifact_owner=ref(retained.ARTIFACT/'owner.json'),
            constructor_controller=ref(retained.OWNER/'result.json'),constructor_reader=ref(C/'p8-symmetric493-reading-01/verification.json'),receiver_archive=ref(archive))
        def load_ref(row):
            need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_reference_changed');return binder.training.read(Path(row['path']).read_bytes())
        for key in binder.AUTHORITY_FIELDS-{'kind','schema_version','producer_root'}:protected[authority[key]['path']]={k:authority[key][k] for k in ('bytes','sha256')}
        binder.validate_authority(authority,load_ref);save(OUT/'authority.json',authority)
        context=dict(authority=authority,sources=sources,source_root=str(OUT/'sources'),input_root=str(OLD_INPUTS))
        save(OUT/'context.json',context);os.environ['AXONE_P8_RUNTIME_BINDING_CONTEXT']=str(OUT/'context.json')
        tests=load('test_p8_scientific_runtime_binding',OWN/'test_p8_scientific_runtime_binding.py');log=io.StringIO()
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'new-tests.log').write_bytes(log.getvalue().encode());state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        need(result.wasSuccessful() and state['source_tests']==dict(tests_run=12,failures=0,errors=0,skipped=0),'new_binding_tests')
        # Snapshot the whole seven-TrainCal budget before publishing candidates.
        # This is read-only and does not reserve OS space or create tickets.
        uri=(Path(old['capacity_registry'])/'capacity.sqlite3').resolve().as_uri()+'?mode=ro'
        with sqlite3.connect(uri,uri=True,timeout=10) as db:
            db.execute('PRAGMA query_only=ON')
            amounts={state_name:db.execute('SELECT COALESCE(SUM('+column+'),0) FROM allocations WHERE state=?',(state_name,)).fetchone()[0]
                     for state_name,column in (('reserved','requested'),('committed','actual'))}
        capacity=lifecycle.DiskCapacity(old['capacity_registry']).capability['capacity_bytes']
        need(capacity-amounts['reserved']-amounts['committed']>=p['aggregate_first_seven_TrainCal_reserved_bytes'],'actual_aggregate_quantity_budget')
        save(OUT/'aggregate-resource-snapshot.json',dict(capacity_bytes=capacity,quantities=amounts,planned_TrainCal_bytes=56*GIB,
            candidates=7,reservations_created=False,Test_admission_included=False))
        generated=OUT/'generated/Bin'/binder.BASE;generated.mkdir(parents=True);rows=[];total=0
        for value,source_ref in zip(values,sources):
            candidate=binder.candidate(value,authority,load_ref,input_bytes,source_ref)
            other=binder.candidate(value,authority,load_ref,input_bytes,source_ref);need(candidate==other,'second_generation_values')
            raw=(json.dumps(candidate,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(raw==(json.dumps(other,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),'second_generation_bytes')
            name=binder.BASE+value['id']+'.json';path=OUT/'generated/Bin'/name;r=save(path,candidate);rows.append(dict(workspace_path=name,**r));total+=r['bytes']
        name=binder.BASE+'authority.json';r=save(OUT/'generated/Bin'/name,authority);rows.append(dict(workspace_path=name,**r));total+=r['bytes']
        name=binder.BASE+'index.json';path=OUT/'generated/Bin'/name;r=save(path,dict(kind='axone_p8_scientific_runtime_candidate_index',schema_version=1,
            cases=7,source_bin_commit=SOURCE_BIN,input_bin_commit=INPUT_BIN,runtime_fingerprint=binder.FINGERPRINT,inputs=rows,
            runtime_execution_allowed=False,actual_resource_ticket=None,permanent_physical_claim_required=True,
            full_scientific_scenario_matrix_declared=False,full_P8_accepted=False));total+=r['bytes']
        need(total<=p['maximum_generated_bytes'] and len(rows)==8,'generated_budget')
        need(all(record(path)==value for path,value in protected.items()),'protected_inputs_changed')
        retained.artifact_ready(lifecycle);need(declaration()[0]==own,'source_changed')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],generated_files=9,generated_bytes=total,cases=7,
            second_generation_byte_identical=True,runtime_fingerprint=binder.FINGERPRINT,index=ref(path),source_inputs_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_runtime_preparation');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_bind494_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
