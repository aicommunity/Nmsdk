"""Finite AX214 source transport and isolated single-job build on .15."""
import ast
import hashlib
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

ctl=Path(r'C:\Projects\nmsdk-axone-control')
data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner')
root='d4bd4bea44b3b29f1e97b5d99fcd6fe6570067ad'
branch='work/axone_timelearner/214-local-arbor-sequence'
out=ctl/'arbor-local-sequence-build-214-owner-01'
assert not out.exists()
out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
state=dict(kind='axone_arbor_local_sequence_build_owner',root_commit=root,finished=False,complete=False,
           models_executed=False,phase='source_transport',compiler_jobs=1)

def save(): (out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
    assert job['all_processes_closed'] and not job['descendants_terminated']

save()
try:
    config=json.loads((ctl/'arbor-local-sequence-build214.json').read_bytes())
    assert config['root']==root
    failure=json.loads((ctl/'arbor-failure-and-source-214-readback-01/compile-failure.json').read_bytes())
    assert failure['complete'] and failure['original_failure_preserved'] and failure['owned_job']['all_processes_closed']
    qualified=json.loads((ctl/'arbor-local-sequence-214-source-01/result.json').read_bytes())
    assert qualified['analysis_complete'] and qualified['native_cases_declared']==15 and qualified['foundation_cases_declared']==113
    with (out/'git.stdout.log').open('wb') as stdout,(out/'git.stderr.log').open('wb') as stderr:
        for row in config['packs']:
            pack=ctl/row['name']
            assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git')
            ref='refs/heads/'+branch
            with pack.open('rb') as stream:
                subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            old=subprocess.run([git,'--git-dir',str(bare),'rev-parse','--verify',ref],stdout=subprocess.PIPE,stderr=stderr)
            current=old.stdout.decode().strip() if old.returncode==0 else '0'*40
            assert current==row['old']
            subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],current],stdout=stdout,stderr=stderr,check=True)
            repo=cache/('Bin' if row['repo']=='bin' else '')
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'fetch','--no-recurse-submodules',
                'origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
        # Rdk has no code delta; explicitly name its existing merged revision.
        bare=ctl/'arbor-source-refresh-transport-01/rdk.git'
        subprocess.run([git,'--git-dir',str(bare),'update-ref','refs/heads/'+branch,
            'd59225a760d62de3ebb5843a0355e8130d6d0dc0','0'*40],stdout=stdout,stderr=stderr,check=True)
        subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/'Rdk'),'fetch','--no-recurse-submodules',
            'origin','refs/heads/'+branch+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    initializer=ctl/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
    assert not sdk.exists()
    args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
        '-RootCommit',root,'-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),
        '-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe',
        '-EvidenceRoot',str(data/'Setup/prepare-arbor-local-sequence-d4bd4bea-01'),'-ExpectedVolumeSerial','CC129017']
    prepare=out/'prepare.py'
    prepare.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
    state['phase']='clean_sdk_preparation';save()
    with OwnedWorker(python=sys.executable,entry=prepare,arguments=[],output=data/'Reviews/prepare-arbor-local-sequence-d4bd4bea-01',
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1200) as worker: job=worker.wait()
    state['prepare_owned_job']=job;save();natural(job)
    entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSequenceBuild.py'
    ast.parse(entry.read_bytes())
    state['phase']='actual_single_compiler_build';save()
    with OwnedWorker(python=sys.executable,entry=entry,arguments=['--root-commit',root,'--family','local_sequence','--output',str(out/'build-controller')],
        output=data/'Reviews/build-arbor-local-sequence-d4bd4bea-01',memory_bytes=6*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*3600) as worker: job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    actual=json.loads((out/'build-controller/result.json').read_bytes())
    assert actual['complete'] and actual['full_sdk_compiled'] and not actual['models_executed']
    state.update(complete=True,phase='compiled_native_acceptance_pending')
except Exception:
    state['error']=traceback.format_exc()
state['finished']=True;save()
raise SystemExit(0 if state['complete'] else 1)
