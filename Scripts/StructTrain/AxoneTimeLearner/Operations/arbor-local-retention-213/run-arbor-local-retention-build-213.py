"""Prepare the qualified local-arbor SDK; compile only after prior build closes."""
import ast,ctypes,hashlib,json,os,subprocess,sys,time,traceback
from ctypes import wintypes
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');root='e39e376c08037faba429d7b05987bdd7d698d54a'
branch='work/axone_timelearner/213-local-arbor-receivers';out=ctl/'arbor-local-retention-213-build-owner-01'
assert not out.exists();out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
state=dict(kind='axone_arbor_local_retention_build_owner',root_commit=root,finished=False,complete=False,
           models_executed=False,phase='source_transport',compiler_jobs=1,previous_failure_promoted=False)
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
    assert job['all_processes_closed'] and not job['descendants_terminated']
save()
try:
    config=read(ctl/'arbor-local-retention-build213.json');assert config['root']==root
    qualified=read(ctl/'arbor-local-retention-213-source-01/result.json')
    assert qualified['analysis_complete'] and qualified['native_cases_declared']==13 and qualified['foundation_cases_declared']==98
    with (out/'git.stdout.log').open('wb') as stdout,(out/'git.stderr.log').open('wb') as stderr:
        for row in config['packs']:
            pack=ctl/row['name'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git');ref='refs/heads/'+branch
            with pack.open('rb') as stream:subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],row['old']],stdout=stdout,stderr=stderr,check=True)
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/('Bin' if row['repo']=='bin' else '')),
                'fetch','--no-recurse-submodules','origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
        bare=ctl/'arbor-source-refresh-transport-01/rdk.git';ref='refs/heads/'+branch
        subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,'d59225a760d62de3ebb5843a0355e8130d6d0dc0','0'*40],stdout=stdout,stderr=stderr,check=True)
        subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/'Rdk'),'fetch','--no-recurse-submodules',
            'origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    initializer=ctl/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8];assert not sdk.exists()
    args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
        '-RootCommit',root,'-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),
        '-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe','-EvidenceRoot',str(data/'Setup/prepare-arbor-local-retention-e39e376c-01'),
        '-ExpectedVolumeSerial','CC129017']
    prepare=out/'prepare.py';prepare.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
    state['phase']='clean_sdk_preparation';save()
    with OwnedWorker(python=sys.executable,entry=prepare,arguments=[],output=data/'Reviews/prepare-arbor-local-retention-e39e376c-01',
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1200) as worker:job=worker.wait()
    state['prepare_owned_job']=job;save();natural(job)
    state['phase']='waiting_for_actual_prior_build_closure';save();deadline=time.monotonic()+86400
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);open_job=kernel.OpenJobObjectW
    open_job.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.LPCWSTR];open_job.restype=wintypes.HANDLE;api=_Windows()
    while True:
        prior=read(ctl/'arbor-sequence-build-210-owner-01/result.json')
        if prior['finished']:break
        request=data/'Reviews/build-arbor-sequence-acff4e48-01/request.json'
        if request.exists():
            name=read(request)['job_name'];handle=open_job(4,False,name)
            try:state['prior_owned_job_observed']=dict(job_name=name,pids=api.pids(handle) if handle else [],open_job_succeeded=bool(handle))
            finally:
                if handle:api.close(handle)
            save()
        assert time.monotonic()<deadline,'prior_build_wait_expired_no_implicit_relaunch'
        time.sleep(20)
    # This is an independent NEW source compilation, not acceptance of the old
    # owner. A failed cleanup stays failed, but all its processes must be closed.
    assert prior['build_owned_job']['all_processes_closed']
    compiled=read(ctl/'arbor-sequence-build-210-owner-01/build-controller/result.json')
    assert compiled['finished'] and compiled['complete'] and compiled['full_sdk_compiled'] and compiled['build_profile_returncode']==0
    state['prior_build_owner_complete']=prior['complete'];state['prior_build_job']=prior['build_owned_job'];save()
    entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSequenceBuild.py';ast.parse(entry.read_bytes())
    state['phase']='actual_single_compiler_local_retention_build';save()
    with OwnedWorker(python=sys.executable,entry=entry,arguments=['--root-commit',root,'--family','local_retention','--output',str(out/'build-controller')],
        output=data/'Reviews/build-arbor-local-retention-e39e376c-01',memory_bytes=6*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*3600) as worker:job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    actual=read(out/'build-controller/result.json');assert actual['complete'] and actual['full_sdk_compiled'] and not actual['models_executed']
    state.update(complete=True,phase='compiled_native_98_acceptance_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete'] else 1)
