import hashlib,json,os,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
config=json.loads((ctl/'bound-main-p6-203-run.json').read_bytes());root=config['root'];short=root[:8]
branch='work/axone_timelearner/203-full-main-p6-bindings';base=ctl/'arbor-source-refresh-transport-01'
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');out=ctl/'bound-main-p6-203-run-01'
assert not out.exists();out.mkdir();state=dict(kind='axone_bound_main_p6_run_owner',schema_version=1,root_commit=root,
    finished=False,complete=False,phase='source_transport',training_repeated=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','');save()
try:
    for row in config['packs']:
        pack=ctl/row['name'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
        with pack.open('rb') as stream:subprocess.run([git,'--git-dir',str(base/(row['repo']+'.git')),'index-pack','--stdin'],stdin=stream,check=True)
        ref='refs/heads/'+branch
        subprocess.run([git,'--git-dir',str(base/(row['repo']+'.git')),'update-ref',ref,row['head'],row['old']],check=True)
        repo=cache/('Bin'if row['repo']=='bin'else'')
        subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'fetch','--no-recurse-submodules',
            'origin',ref+':refs/remotes/origin/'+branch],check=True)
    initializer=ctl/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/short;assert not sdk.exists()
    entry=out/'prepare.py'
    entry.write_text('import subprocess\nargs='+repr(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
        '-RootCommit',root,'-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),
        '-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe','-EvidenceRoot',str(data/'Setup'/('prepare-bound-main-p6-'+short+'-01')),
        '-ExpectedVolumeSerial','CC129017'])+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\73847de2')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    def natural(job):
        assert job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
    state['phase']='preparing_full_bound_sdk';save()
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=data/'Reviews'/('prepare-bound-main-p6-'+short+'-01'),
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1200)as w:job=w.wait()
    state['prepare_owned_job']=job;save();natural(job)
    state['phase']='owned_build_admission_and_matrix_sequence';save()
    with OwnedWorker(python=sys.executable,entry=ctl/'bound-main-p6-203-steps.py',arguments=[],
        output=data/'Reviews'/('bound-main-p6-full-run-'+short+'-01'),memory_bytes=32*1024**3,
        maximum_processes=160,maximum_wall_seconds=35*86400)as w:job=w.wait()
    state['sequence_owned_job']=job;save();natural(job)
    state['complete']=True
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
