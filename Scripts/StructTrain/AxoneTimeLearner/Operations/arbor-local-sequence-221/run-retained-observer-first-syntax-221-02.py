"""First compiler execution after a closed, proven pre-compiler owner failure."""
import hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
root='1bbf1e8f7d68eeeb8c706ec76a2c1e3f14083cf3';sdk=Path(r'C:\Projects\nmsdk-axone-sdks\1bbf1e8f')
out=ctl/'arbor-local-sequence-build-221-owner-02'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(p.read_bytes())
def record(p):
    raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
state=dict(kind='axone_retained_observer_first_compiler_after_context_preflight',root_commit=root,
    finished=False,complete=False,models_executed=False,syntax_repeated=False,build_repeated=False,
    original_failed_owner_preserved=True,phase='prove_compiler_not_started')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    original=ctl/'arbor-local-sequence-build-221-owner-01/result.json';old=read(original)
    assert old['finished']and not old['complete']and old['root_commit']==root and old['phase']=='fresh_exact_sdk'
    assert 'assert not context.exists()'in old['error']and 'syntax_owned_job'not in old and 'build_owned_job'not in old
    natural(old['prepare_owned_job'])
    before=source_closure(sdk);assert before['root']['head']==root and all(v['status']==''for v in before.values())
    for path in(ctl/'arbor-syntax-221-01',data/'Reviews/arbor-syntax-221-01',
        Path(r'C:\Projects\nmsdk-axone-builds\1bbf1e8f-arbor-local-sequence-release-01'),
        data/'Runtime/1bbf1e8f-arbor-local-sequence-release-01',data/'Builds/build-arbor-local-sequence-1bbf1e8f-01'):
        assert not path.exists(),'compiler_or_build_already_started'
    context=ctl/'arbor-compiler-context-221-01/result.json';actual=read(context)
    assert actual['complete']and not actual['compiler_executed']and not actual['models_executed']
    assert actual['context_root']=='feb4102c24bcf19c7a0c8f394fa6ccb074c4a3f7'and len(actual['commands'])==6
    assert record(Path(actual['cache']['path']))==actual['cache']
    state.update(original_owner_record=record(original),existing_context_record=record(context),phase='first_six_msvc_syntax_checks');save()
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSyntaxPreflight.py',
        arguments=['--source-root',str(sdk),'--root-commit',root,'--output',str(ctl/'arbor-syntax-221-01')],
        output=data/'Reviews/arbor-syntax-221-01',memory_bytes=6*1024**3,maximum_processes=16,
        maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['syntax_owned_job']=job;save();natural(job)
    syntax=read(ctl/'arbor-syntax-221-01/result.json')
    assert syntax['complete']and syntax['syntax_files_checked']==6 and len(syntax['commands'])==6
    assert all(r['returncode']==0 for r in syntax['commands'])and not syntax['models_executed']
    state['phase']='first_full_single_compiler_build';save()
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSequenceBuild.py',
        arguments=['--root-commit',root,'--family','local_sequence','--output',str(out/'build-controller')],
        output=data/'Reviews/build-arbor-local-sequence-1bbf1e8f-01',memory_bytes=6*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    built=read(out/'build-controller/result.json')
    assert built['complete']and built['full_sdk_compiled']and not built['models_executed']and source_closure(sdk)==before
    state.update(complete=True,phase='compiled_native_115_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
