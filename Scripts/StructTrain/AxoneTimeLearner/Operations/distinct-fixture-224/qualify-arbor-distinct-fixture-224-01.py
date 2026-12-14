import ast,hashlib,json,os,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');config=json.loads((ctl/'source224.json').read_bytes());root=config['root']
out=ctl/'arbor-distinct-fixture-224-owner-01';assert not out.exists();out.mkdir()
state=dict(kind='axone_distinct_fixture_source_owner',root_commit=root,finished=False,complete=False,models_executed=False,phase='source_transport')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
try:
    with(out/'git.stdout.log').open('wb')as stdout,(out/'git.stderr.log').open('wb')as stderr:
        for row in config['packs']:
            pack=ctl/row['name'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git');branch='work/axone_timelearner/224-distinct-fixture-artifacts';ref='refs/heads/'+branch
            with pack.open('rb')as stream:subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            current=subprocess.run([git,'--git-dir',str(bare),'rev-parse','--verify',ref],stdout=subprocess.PIPE,stderr=stderr)
            previous=current.stdout.decode().strip()if current.returncode==0 else'0'*40
            assert previous in('0'*40,row['head'])
            if previous!=row['head']:
                subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],previous],stdout=stdout,stderr=stderr,check=True)
            repo=cache/('Bin'if row['repo']=='bin'else'Libraries/Nmsdk-PulseLib'if row['repo']=='pulse'else'')
            with pack.open('rb')as stream:
                subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'fetch','--no-recurse-submodules',
                'origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    name='Prepare-Server15ArborLocalSequenceSource.py'
    raw=subprocess.check_output([git,'-C',str(cache),'show',root+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
    ast.parse(raw);entry=out/name;entry.write_bytes(raw)
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    state['phase']='actual_source_declaration_qualification';save()
    with OwnedWorker(python=sys.executable,entry=entry,
        arguments=['--root-commit',root,'--output',str(ctl/'arbor-distinct-fixture-224-source-01')],
        output=data/'Reviews/arbor-distinct-fixture-224-source-01',memory_bytes=2*1024**3,
        maximum_processes=16,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['owned_job']=job;save()
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
    result=json.loads((ctl/'arbor-distinct-fixture-224-source-01/result.json').read_bytes())
    assert result['analysis_complete']and result['native_cases_declared']==17 and result['foundation_cases_declared']==115
    state.update(complete=True,phase='declarations_ready_native_compilation_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
