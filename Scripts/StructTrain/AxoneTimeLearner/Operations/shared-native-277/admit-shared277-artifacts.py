"""Wait for the first full build and admit its exact artifacts; never run Native."""
import hashlib,importlib.util,json,os,shutil,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');QUAL=C/'shared-native277-source-qualification-01';SOURCE=QUAL/'source'
OWN=C/'shared-native277-source-01';OUT=C/'shared-native277-artifact-owner-01';REVIEW=DATA/'Reviews/shared-native277-artifact-admission-01'
RUNTIME=DATA/'Runtime/3fad7436-shared-foundations-projection-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def sources():
    manifest=read(OWN/'source.json');q=read(QUAL/'result.json');owner=read(C/'shared-native277-source-envelope-01/result.json')
    assert owner['finished']and owner['complete']and natural(owner['owned_job'])and owner['qualification']==q
    assert q['finished']and q['complete']and q['checks']['tests_run']==32 and natural(q['checks_owned_job'])
    row=next(r for r in manifest['files']if Path(r['workspace_path']).name==Path(__file__).name)
    assert record(__file__)=={k:row[k]for k in('bytes','sha256')}
    published=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['root_commit']+':'+row['workspace_path']],creationflags=0x08000000)
    assert published==Path(__file__).read_bytes()
    path=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/shared_training_foundations_contract.py'
    spec=importlib.util.spec_from_file_location('shared277_contract',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    protocol=Path(q['generated_protocol']['path']);assert record(protocol)=={k:q['generated_protocol'][k]for k in('bytes','sha256')}
    recipe=read(protocol);gate=path.with_name('Run-Server15NativeGate.py');module.admit_source(recipe,SDK,gate)
    return module,recipe,gate
def worker():
    state=dict(kind='axone_shared216_completed_artifact_admission',finished=False,complete=False,models_executed=False,compiler_repeated=False,
        native216_started=False,scheduler_coordination_still_required=True,full_P8_accepted=False)
    try:
        c,recipe,gate=sources();before=source_closure(SDK);c.build_admission(DATA)
        original=DATA/'Runtime'/c.BUILD_NAME;files=c.inventory(original)
        projected={n:r for n,r in files.items()if not(n.startswith('Lib.CMake/')and n.lower().endswith('.lib'))}
        assert projected and shutil.disk_usage(DATA).free>=64*1024**3+sum(r['bytes']for r in projected.values())
        assert not RUNTIME.exists(),'fresh_projection_required_do_not_repeat_build';RUNTIME.mkdir()
        for name in sorted(projected):
            target=RUNTIME/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original/name,target)
        assert c.inventory(RUNTIME)==projected
        proof=c.admit_runtime(recipe,SDK,gate,data=DATA,runtime=RUNTIME,cache=Path(r'C:\Projects\nmsdk-axone-builds')/c.BUILD_NAME/'CMakeCache.txt',
            wall_seconds=recipe['maximum_wall_seconds'],memory_bytes=recipe['maximum_memory_bytes'],partition='all',case_id=None)
        assert source_closure(SDK)==before
        state.update(complete=True,admission=proof,runtime_projection=str(RUNTIME),completed_artifacts_projected_without_rebuild=True,
            static_link_archives_excluded=[n for n in files if n not in projected])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_shared216_artifact_owner',finished=False,complete=False,
        models_executed=False,compiler_repeated=False,native216_started=False,phase='waiting_for_original_build_closure')
    def update():save(OUT/'result.json',state)
    update()
    try:
        sources();deadline=time.monotonic()+7*3600
        while True:
            built=read(C/'shared-sdk275-build-owner-01/result.json')
            observer=read(C/'shared-sdk275-auxiliary-observer-01/result.json')
            if built['finished']and observer['finished']:break
            assert time.monotonic()<deadline,'original_build_closure_wait_deadline';time.sleep(10)
        assert observer['complete'];state['phase']='admitting_original_closed_artifacts';update()
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800)as worker_job:job=worker_job.wait()
        state['owned_job']=job;update();assert natural(job);proof=read(REVIEW/'verification.json');assert proof['finished']and proof['complete']
        state.update(complete=True,phase='full216_Native_not_started_scheduler_fence_required',verification=proof)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
