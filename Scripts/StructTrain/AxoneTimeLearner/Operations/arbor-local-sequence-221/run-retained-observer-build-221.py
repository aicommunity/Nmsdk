"""Prepare one fresh exact SDK, check six units, then its first full build."""
import ast,hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner')
config=json.loads((ctl/'arbor-local-sequence-build221.json').read_bytes())
root=config['root'];branch='work/axone_timelearner/221-retained-receiver-observer-cast'
sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
out=ctl/'arbor-local-sequence-build-221-owner-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
state=dict(kind='axone_retained_observer_first_build_owner',root_commit=root,finished=False,
    complete=False,models_executed=False,syntax_repeated=False,build_repeated=False,phase='source_transport')
def read(p):return json.loads(p.read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    qualified=read(ctl/'arbor-local-sequence-221-source-01/result.json')
    assert qualified['analysis_complete']and qualified['native_cases_declared']==17 and qualified['foundation_cases_declared']==115
    failure=read(ctl/'arbor-retained-observer-failure-221-readback-01/result.json')
    assert failure['complete']and failure['original_failure_preserved']and not failure['models_executed']
    with(out/'git.stdout.log').open('xb')as stdout,(out/'git.stderr.log').open('xb')as stderr:
        for row in config['repositories']:
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git')
            if row.get('pack'):
                pack=ctl/row['pack'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
                with pack.open('rb')as stream:
                    subprocess.run([git,'-c','gc.auto=0','--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            ref='refs/heads/'+branch
            probe=subprocess.run([git,'--git-dir',str(bare),'rev-parse','--verify',ref],stdout=subprocess.PIPE,stderr=stderr)
            current=probe.stdout.decode().strip()if probe.returncode==0 else'0'*40
            assert current==row['old'],(row['repo'],current,row['old'])
            subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],current],stdout=stdout,stderr=stderr,check=True)
            repo=cache/row['path']
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'fetch','--no-recurse-submodules',
                'origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    initializer=ctl/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
    assert not sdk.exists()
    args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
        '-RootCommit',root,'-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),
        '-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe',
        '-EvidenceRoot',str(data/('Setup/prepare-arbor-local-sequence-'+root[:8]+'-01')),'-ExpectedVolumeSerial','CC129017']
    entry=out/'prepare.py';entry.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
    state['phase']='fresh_exact_sdk';save()
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=data/('Reviews/prepare-arbor-local-sequence-'+root[:8]+'-01'),
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1200)as worker:job=worker.wait()
    state['prepare_owned_job']=job;save();natural(job)
    context=ctl/'arbor-compiler-context-221-01/result.json'
    assert not context.exists()
    context_entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Operations/arbor-local-sequence-221/read-compiler-context-221.py'
    subprocess.run([sys.executable,'-I','-S','-B',str(context_entry)],check=True,creationflags=0x08000000)
    state['phase']='six_actual_msvc_syntax_checks';save()
    entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSyntaxPreflight.py';ast.parse(entry.read_bytes())
    with OwnedWorker(python=sys.executable,entry=entry,arguments=['--source-root',str(sdk),'--root-commit',root,
        '--output',str(ctl/'arbor-syntax-221-01')],output=data/'Reviews/arbor-syntax-221-01',
        memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['syntax_owned_job']=job;save();natural(job)
    syntax=read(ctl/'arbor-syntax-221-01/result.json')
    assert syntax['complete']and syntax['syntax_files_checked']==6 and len(syntax['commands'])==6
    assert all(r['returncode']==0 for r in syntax['commands'])and not syntax['models_executed']
    state['phase']='first_full_single_compiler_build';save()
    entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSequenceBuild.py'
    with OwnedWorker(python=sys.executable,entry=entry,arguments=['--root-commit',root,'--family','local_sequence',
        '--output',str(out/'build-controller')],output=data/('Reviews/build-arbor-local-sequence-'+root[:8]+'-01'),
        memory_bytes=6*1024**3,maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    built=read(out/'build-controller/result.json')
    assert built['complete']and built['full_sdk_compiled']and not built['models_executed']
    state.update(complete=True,phase='compiled_native_115_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
