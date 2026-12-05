"""Import exact published refs, prepare a fresh SDK and start its first host build."""
import hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');config=json.loads((ctl/'main-peer-host-build223-02.json').read_bytes())
root=config['root'];branch='work/axone_timelearner/223-peer-main-native';sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
out=ctl/'main-peer-host-build-223-owner-02';assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
state=dict(kind='axone_main_peer_host_first_build_owner',root_commit=root,finished=False,complete=False,
    models_executed=False,old_runtime_admission_transferred=False,build_repeated=False,phase='source_transport')
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    qualified=read(ctl/'main-peer-host-223-source-01/result.json')
    assert qualified['complete']and qualified['cpp_cases_declared']==33 and qualified['scientific_conditions_preserved']==260
    prior=read(ctl/'arbor-local-sequence-build-221-owner-03/result.json')
    assert prior['finished']and prior['build_owned_job']['all_processes_closed'],'previous_p8_build_not_closed'
    with(out/'git.stdout.log').open('xb')as stdout,(out/'git.stderr.log').open('xb')as stderr:
        failed=read(ctl/'main-peer-host-build-223-owner-01/result.json')
        assert failed['finished']and not failed['complete']and failed['phase']=='fresh_exact_sdk'
        assert failed['prepare_owned_job']['all_processes_closed']and 'build_owned_job'not in failed
        diagnosis=read(ctl/'main-peer-host-init-readback-223-01/result.json')
        assert diagnosis['complete']and not diagnosis['sdk_modified']and diagnosis['root']['returncode']==0
        for name in('Libraries/Nmsdk-PulseLib','Rdk'):assert diagnosis['modules'][name]['stdout']==''
        # Shared clones must find every new HEAD blob in their reference cache.
        # A filtered fetch stores commits/trees but need not store these blobs.
        # Import the exact publication packs into the object caches as well as
        # the private transport. No cached or frozen worktree is checked out.
        for name,relative in [('223-source-root-01.pack',''),('223-build-root-01.pack',''),
                              ('223-source-bin-01.pack','Bin'),('223-build-bin-01.pack','Bin')]:
            with(ctl/name).open('rb')as stream:
                subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/relative),
                    'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
        for row in config['repositories']:
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git')
            if row.get('pack'):
                pack=ctl/row['pack'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
                with pack.open('rb')as stream:subprocess.run([git,'-c','gc.auto=0','--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
                with pack.open('rb')as stream:
                    subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/row['path']),
                        'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            ref='refs/heads/'+branch
            probe=subprocess.run([git,'--git-dir',str(bare),'rev-parse','--verify',ref],stdout=subprocess.PIPE,stderr=stderr)
            old=probe.stdout.decode().strip()if probe.returncode==0 else'0'*40
            assert old==row['old'],(row['repo'],old,row['old'])
            subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],old],stdout=stdout,stderr=stderr,check=True)
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/row['path']),
                'fetch','--no-recurse-submodules','origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    initializer=ctl/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
    assert not sdk.exists()
    args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
        '-RootCommit',root,'-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),
        '-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe',
        '-EvidenceRoot',str(data/('Setup/prepare-main-peer-host-'+root[:8]+'-01')),'-ExpectedVolumeSerial','CC129017']
    entry=out/'prepare.py';entry.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
    state['phase']='fresh_exact_sdk';save()
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=data/('Reviews/prepare-main-peer-host-'+root[:8]+'-01'),
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['prepare_owned_job']=job;save();natural(job)
    state['phase']='first_canonical_unit_syntax_then_full_build';save()
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15MainPeerHostBuild.py',
        arguments=['--root-commit',root,'--output',str(out/'build-controller')],
        output=data/('Reviews/build-main-peer-host-'+root[:8]+'-01'),memory_bytes=6*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    built=read(out/'build-controller/result.json')
    assert built['complete']and built['full_sdk_compiled']and not built['models_executed']
    state.update(complete=True,phase='new_cpp33_and_physical_qualifications_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
