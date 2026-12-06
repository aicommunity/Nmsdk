"""Publish the exact full216 contract for the shared-training SDK; no models or builds."""
import ast,hashlib,importlib.util,json,os,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');OWN=CTL/'shared-native277-source-01';OUT=CTL/'shared-native277-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
assert not OUT.exists();OUT.mkdir()

def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p);return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def git(*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),*args],creationflags=0x08000000)
def save():(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
state=dict(kind='axone_shared216_source_qualification',finished=False,complete=False,models_executed=False,compilers_executed=False,new_physical_tests_executed=0)
save()
try:
    manifest=read(OWN/'source.json');before=source_closure(SDK);pack=CTL/manifest['pack']['name']
    for role in('NativeChecks','Reviews','Seals'):
        assert not(DATA/role/'shared-training-foundations216-3fad7436-01').exists(),'216_native_already_started_do_not_change_limits'
    assert record(pack)=={k:manifest['pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
    files=[];source=OUT/'source'
    for row in manifest['files']:
        raw=git('show',manifest['root_commit']+':'+row['workspace_path']);ast.parse(raw,filename=row['workspace_path'])
        target=source/row['workspace_path'];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        assert record(target)=={k:row[k]for k in('bytes','sha256')}
        files.append(dict(workspace_path=row['workspace_path'],**record(target)))
    entry=OWN/'qualify-shared277-source.py';assert entry.read_bytes().replace(b'\r\n',b'\n')==git('show',manifest['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/Operations/shared-native-277/qualify-shared277-source.py')
    state.update(root_commit=manifest['root_commit'],compiled_root_commit=before['root']['head'],source_files_verified=len(files),phase='real_source_contract_checks');save()
    with OwnedWorker(python=sys.executable,entry=source/'Scripts/StructTrain/AxoneTimeLearner/Operations/shared-native-277/check-shared277-contract.py',
        arguments=[],output=DATA/'Reviews/shared-native277-source-checks-01',memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['checks_owned_job']=job;save();checks=read(DATA/'Reviews/shared-native277-source-checks-01/checks.json');state['checks']=checks;save()
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
    assert checks['complete']and checks['tests_run']==32 and checks['failures']==checks['errors']==checks['skipped']==0
    path=source/'Scripts/StructTrain/AxoneTimeLearner/shared_training_foundations_contract.py';spec=importlib.util.spec_from_file_location('cohort258_contract',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    tools=dict(root_commit=manifest['root_commit'],records=[module.source_record(source,n)for n in module.TOOLS])
    protocol=module.contract(SDK,tools);module.admit_source(protocol,SDK,source/module.TOOLS[0])
    target=OUT/'published'/module.OUTPUT;target.parent.mkdir(parents=True);target.write_text(json.dumps(protocol,indent=2)+'\n')
    assert source_closure(SDK)==before and all(record(source/r['workspace_path'])=={k:r[k]for k in('bytes','sha256')}for r in files)
    state.update(complete=True,physical_tests_declared=216,compiled_SDK_unchanged=True,source_projection_unchanged=True,
        generated_protocol=dict(path=str(target),**record(target)),phase='completed_artifact_admission_and_real216_native_execution_still_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
