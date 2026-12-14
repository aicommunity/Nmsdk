"""Build changed P8 fixture code in a new SDK; never repeat scientific Native."""
import ctypes,hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');config=json.loads((ctl/'arbor-distinct-build224.json').read_bytes())
root=config['root'];branch='work/axone_timelearner/224-distinct-fixture-artifacts';sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
out=ctl/'arbor-distinct-fixture-build-224-owner-01';assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
state=dict(kind='axone_distinct_fixture_first_build_owner',root_commit=root,finished=False,complete=False,
    models_executed=False,build_repeated=False,compiler_jobs=3,phase='source_transport')
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    source=read(ctl/'arbor-distinct-fixture-224-source-01/result.json')
    assert source['analysis_complete']and source['native_cases_declared']==17 and source['foundation_cases_declared']==115
    original=read(ctl/'arbor-foundation-failure-224-01/result.json')
    assert original['complete']and original['completed_cases']==115 and original['failed_cases']==15
    assert original['all_owned_jobs_closed']and original['original_failure_preserved']and not original['native_repeated']
    with(out/'git.stdout.log').open('xb')as stdout,(out/'git.stderr.log').open('xb')as stderr:
        for row in config['repositories']:
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git');repo=cache/row['path']
            if row.get('pack'):
                pack=ctl/row['pack'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
                for args in([git,'-c','gc.auto=0','--git-dir',str(bare),'index-pack','--stdin'],
                    [git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin']):
                    with pack.open('rb')as stream:subprocess.run(args,stdin=stream,stdout=stdout,stderr=stderr,check=True)
            ref='refs/heads/'+branch
            probe=subprocess.run([git,'--git-dir',str(bare),'rev-parse','--verify',ref],stdout=subprocess.PIPE,stderr=stderr)
            old=probe.stdout.decode().strip()if probe.returncode==0 else'0'*40
            assert old==row['old'],(row['repo'],old,row['old'])
            subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],old],stdout=stdout,stderr=stderr,check=True)
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),
                'fetch','--no-recurse-submodules','origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    initializer=ctl/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
    assert not sdk.exists()
    args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
        '-RootCommit',root,'-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),
        '-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe',
        '-EvidenceRoot',str(data/('Setup/prepare-distinct-fixture-'+root[:8]+'-01')),'-ExpectedVolumeSerial','CC129017']
    entry=out/'prepare.py';entry.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
    state['phase']='fresh_exact_sdk';save()
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=data/('Reviews/prepare-distinct-fixture-'+root[:8]+'-01'),
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['prepare_owned_job']=job;save();natural(job)
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    m=Memory();m.length=ctypes.sizeof(m);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    assert kernel.GlobalMemoryStatusEx(ctypes.byref(m))and m.available_physical>=14*1024**3,'three_compiler_memory_preflight'
    state.update(phase='first_full_three_compiler_build',available_memory_before_build=int(m.available_physical));save()
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSequenceBuild.py',
        arguments=['--root-commit',root,'--family','local_sequence','--compiler-jobs','3','--output',str(out/'build-controller')],
        output=data/('Reviews/build-arbor-local-sequence-'+root[:8]+'-01'),memory_bytes=12*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    built=read(out/'build-controller/result.json')
    assert built['complete']and built['full_sdk_compiled']and built['compiler_jobs']==3 and not built['models_executed']
    state.update(complete=True,phase='changed_source_native_115_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
