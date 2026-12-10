"""Qualify seven prospective P8 TrainCal cases; no model, compiler or Native."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
OWN=C/'p8-private488-source-01'
OUT=D/'Reviews/p8-private-cases488-01'
JOB=C/'p8-private-cases488-job-01'
INPUT_BIN='8f985b17b6e245e4f4950912d67cc1666a1abd7e'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')


def need(condition,reason):
    if not condition:raise ValueError('P8_private488_'+reason)


def record(path):
    path=Path(path);before=path.stat();need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=digest)


def read(path):
    need(0<Path(path).stat().st_size<=1024**2,'metadata_size');return json.loads(Path(path).read_bytes())


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=1024**2,'published_input');return done.stdout


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=1024**2,'one_file_bound')
    with Path(path).open('xb') as stream:stream.write(raw)
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def declaration():
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_private488_source' and len(own['files'])==8,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_private488_preparation',schema_version=1,input_bin_commit=INPUT_BIN,input_files=62,source_tests=16,
        first_cohort_cases=7,builder_recipes=5,generated_files=9,maximum_generated_bytes=16*1024**2,
        models_allowed=False,compiler_allowed=False,native_allowed=False,P7_results_required=False,full_P8_accepted=False,
        full_scientific_scenario_matrix_declared=False,limits=dict(memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=900)), 'published_scope')
    old=D/'Reviews/p8-training-inputs486-01/verification.json';need(record(old)==dict(bytes=1033,sha256='5acf37013b40fa44db83c391c4e7f4b6ddfb4c2d0a9faea654e967e270149072'),'retained486_source_qualification')
    result=read(D/'Reviews/p8-training-inputs486-01/owner.json')
    need(result['all_processes_closed'] is True and result['returncode']==0 and result['validity']=='valid' and result['descendants_terminated'] is False,'closed486_not_repeated')
    return own,p


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_executed=False,full_P8_accepted=False,full_scientific_scenario_matrix_declared=False)
    try:
        need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
        own,p=declaration();sys.path.insert(0,str(OWN))
        modules={name:load(name,OWN/(name+'.py')) for name in ('p8_common_input_panels','p8_training_input_bindings','p8_independent_evaluation','p8_joint_calibration','p8_private_scientific_case')}
        case=modules['p8_private_scientific_case'];panels=modules['p8_common_input_panels'];training=modules['p8_training_input_bindings']
        factors=set(case.FIRST_COHORT)|{(25,2,panels.POLICIES[1],0,initial,method,case.SCHEDULES[0]) for initial in training.INITIALS for method in training.METHODS}|{(25,16,panels.POLICIES[1],0,'uniform','managed',case.SCHEDULES[0])}
        names={name for f in factors for name in case.input_paths(*f[:6]).values()}
        for count in panels.RECIPIENTS:
            rows=case.input_paths(25,count,panels.POLICIES[1],0,'uniform','managed');names.update(rows[k] for k in ('training_binding','panel','corpus','prototype'))
        need(len(names)==62,'complete_sixty_two_inputs');inputs={};references={};size=0
        for name in sorted(names):
            raw=blob(INPUT_BIN,name,CACHE/'Bin');target=OUT/'inputs/Bin'/name;target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write(raw)
            inputs[name]=raw;references[name]=record(target);size+=len(raw);need(size<=16*1024**2,'input_budget')
        save(OUT/'input-inventory.json',references);os.environ.update(AXONE_P8_PRIVATE_CASE_INPUT_ROOT=str(OUT/'inputs/Bin'),AXONE_P8_PRIVATE_CASE_INPUT_BIN=INPUT_BIN)
        tests=load('test_p8_private_scientific_case',OWN/'test_p8_private_scientific_case.py');log=io.StringIO()
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        raw=log.getvalue().encode();need(len(raw)<=1024**2,'test_log_bound')
        with (OUT/'new-tests.log').open('xb') as stream:stream.write(raw)
        state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        need(result.wasSuccessful() and state['source_tests']==dict(tests_run=16,failures=0,errors=0,skipped=0),'new_source_tests')
        values=case.first_cohort(inputs.__getitem__,input_bin_commit=INPUT_BIN);other=case.first_cohort(inputs.__getitem__,input_bin_commit=INPUT_BIN)
        rows=[];total=0
        for id,value in values.items():
            need(value==other[id],'second_generation_values');raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
            need(raw==(json.dumps(other[id],sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),'second_generation_bytes')
            name=case.BASE+id+'.json';target=OUT/'generated/Bin'/name;target.parent.mkdir(parents=True,exist_ok=True);ref=save(target,value)
            rows.append(dict(workspace_path=name,**ref));total+=ref['bytes']
        recipes=[]
        for count in panels.RECIPIENTS:
            names=case.input_paths(25,count,panels.POLICIES[1],0,'uniform','managed')
            value=training.read(inputs[names['training_binding']]);training.validate(value,inputs[names['panel']],inputs[names['corpus']],inputs[names['prototype']]);recipes.append(value)
        name=case.BASE+'M4-symmetric-builder-inputs.json';target=OUT/'generated/Bin'/name
        ref=save(target,dict(kind='axone_p8_symmetric_build_recipes',schema_version=1,runtime_execution_allowed=False,cases=recipes,model_calculations_allowed=False))
        rows.append(dict(workspace_path=name,**ref));total+=ref['bytes']
        name=case.BASE+'index.json';target=OUT/'generated/Bin'/name
        ref=save(target,dict(kind='axone_p8_private_first_scientific_cohort_source_index',schema_version=1,cases=7,builder_recipes=5,
            input_bin_commit=INPUT_BIN,runtime_execution_allowed=False,full_scientific_scenario_matrix_declared=False,models_executed=False,
            single_receiver_targets_are_new_matrix7=True,full_P8_accepted=False,inputs=rows))
        total+=ref['bytes'];need(total<=p['maximum_generated_bytes'] and len(rows)==8,'generated_bounds')
        for name,expected in references.items():need(record(OUT/'inputs/Bin'/name)==expected,'input_changed')
        for row in rows:need(record(OUT/'generated/Bin'/row['workspace_path'])=={k:row[k] for k in ('bytes','sha256')},'generated_file_changed')
        need(declaration()[0]==own,'source_changed')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],input_files=62,generated_files=9,
            first_cohort_cases=7,builder_recipes=5,generated_bytes=total,second_generation_byte_identical=True,
            index=dict(path=str(target),**ref))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:] and not OUT.exists(),'fresh_source_preparation');OUT.mkdir();sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_private488_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=900) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,component=record(OWN/'bounded_windows_job_membership.py'),observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if closed['execution']=='completed' and closed['returncode']==0 and closed['validity']=='valid' and closed['all_processes_closed'] and not closed['descendants_terminated'] else 1


if __name__=='__main__':raise SystemExit(main())
