import ast,hashlib,json,os,re,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');config=json.loads((ctl/'source211.json').read_bytes());root=config['root']
out=ctl/'compiled-bound-p6-211-source-01';assert not out.exists();out.mkdir()
state=dict(kind='axone_compiled_bound_p6_211_owner',root_commit=root,finished=False,complete=False,phase='source_transport',build_repeated=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
save()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
try:
    pack=ctl/config['name'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==config['sha256']
    bare=ctl/'arbor-source-refresh-transport-01/root.git';branch='work/axone_timelearner/211-compiled-bound-p6-admission';ref='refs/heads/'+branch
    with pack.open('rb')as stream,(out/'git.stdout.log').open('wb')as stdout,(out/'git.stderr.log').open('wb')as stderr:
        subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
        subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,root,'0'*40],stdout=stdout,stderr=stderr,check=True)
        subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache),'fetch','--no-recurse-submodules',
            'origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    for name in ('Run-Server15CompiledBoundP6Continuation.py','test_compiled_bound_p6_continuation.py'):
        raw=subprocess.check_output([git,'-C',str(cache),'show',root+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
        ast.parse(raw);(out/name).write_bytes(raw)
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    state['phase']='metadata_guards';save()
    review=data/'Reviews/compiled-bound-p6-211-tests-01'
    with OwnedWorker(python=sys.executable,entry=out/'test_compiled_bound_p6_continuation.py',arguments=['-v'],
        output=review,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=120)as worker:job=worker.wait()
    state['tests_owned_job']=job;save();natural(job)
    log=(review/'stderr.log').read_bytes();assert re.search(rb'Ran 6 tests.*\nOK\s*$',log,re.S)and b'skipped='not in log
    state.update(tests_passed=6,phase='actual_cpp25_then_first_main_group');save()
    with OwnedWorker(python=sys.executable,entry=out/'Run-Server15CompiledBoundP6Continuation.py',
        arguments=['--producer-root',root,'--output',str(ctl/'compiled-bound-p6-211-01/controller')],
        output=data/'Reviews/compiled-bound-p6-211-sequence-01',memory_bytes=32*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*86400)as worker:job=worker.wait()
    state['continuation_owned_job']=job;save();natural(job);state['complete']=True
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
