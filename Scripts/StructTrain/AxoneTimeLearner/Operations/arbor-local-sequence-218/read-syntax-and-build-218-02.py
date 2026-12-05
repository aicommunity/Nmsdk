"""Admit actual syntax evidence separately; retain the failed supervisor owner.

This starts the first full build of this exact SDK, not another syntax attempt.
It grants no Native or scientific admission and never reclassifies the old Job.
"""
import hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
root='feb4102c24bcf19c7a0c8f394fa6ccb074c4a3f7';sdk=Path(r'C:\Projects\nmsdk-axone-sdks\feb4102c')
out=ctl/'arbor-local-sequence-build-218-owner-02'
assert socket.gethostname().upper()=='AQUA3060' and not out.exists();out.mkdir()
state=dict(kind='axone_arbor_independent_syntax_first_build',root_commit=root,finished=False,complete=False,
           models_executed=False,syntax_repeated=False,build_repeated=False,phase='independent_syntax_readback')
def read(p):return json.loads(p.read_bytes())
def record(p):
    raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    syntax=ctl/'arbor-syntax-218-01/result.json';actual=read(syntax)
    owner=ctl/'arbor-local-sequence-syntax-218-owner-01/result.json';old=read(owner);job=old['syntax_owned_job']
    blocked=ctl/'arbor-local-sequence-build-218-owner-01/result.json';blocked_value=read(blocked)
    assert old['finished'] and not old['complete'] and old['root_commit']==root
    assert job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed']
    assert job['execution']=='descendants_remaining' and job['descendants_terminated']
    assert blocked_value['finished'] and not blocked_value['complete'] and 'build_owned_job'not in blocked_value
    assert actual['root_commit']==root and actual['finished'] and actual['complete']
    assert actual['syntax_files_checked']==2 and len(actual['commands'])==2
    assert actual['source_unchanged'] and actual['context_source_unchanged']
    assert not actual['models_executed'] and not actual['full_sdk_compiled'] and not actual['object_files_emitted_in_output']
    assert [r['workspace_path']for r in actual['commands']]==[
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborLocalSequence.cpp',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp']
    for row in actual['commands']:
        assert row['returncode']==0
        assert record(sdk/row['workspace_path'])==row['source']
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
    sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    assert source_closure(sdk)==actual['source_before']
    assert source_closure(Path(r'C:\Projects\nmsdk-axone-sdks\d4bd4bea'))==actual['context_source_before']
    assert record(Path(actual['compiler']['path']))==actual['compiler']
    for path in (Path(r'C:\Projects\nmsdk-axone-builds\feb4102c-arbor-local-sequence-release-01'),
                 data/'Runtime/feb4102c-arbor-local-sequence-release-01',data/'Builds/build-arbor-local-sequence-feb4102c-01'):
        assert not path.exists(),'full_build_already_started'
    admission=dict(kind='axone_arbor_independent_syntax_readback',complete=True,root_commit=root,
        syntax_files_checked=2,compiler_returncodes=[0,0],source_unchanged=True,context_source_unchanged=True,
        full_sdk_compiled=False,models_executed=False,native_tests_executed=False,original_failed_owner_preserved=True,
        original_syntax_owned_job=job,terminated_auxiliary_identity='unknown; no VCTIP attribution made',
        scope='Actual syntax evidence only; failed supervisor result remains failed',
        evidence=[record(p)for p in(syntax,owner,blocked)])
    (out/'syntax-admission.json').write_text(json.dumps(admission,indent=2)+'\n')
    state['phase']='first_full_single_compiler_build';save()
    entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSequenceBuild.py'
    with OwnedWorker(python=sys.executable,entry=entry,
        arguments=['--root-commit',root,'--family','local_sequence','--output',str(out/'build-controller')],
        output=data/'Reviews/build-arbor-local-sequence-feb4102c-01',memory_bytes=6*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
    state['build_owned_job']=job;save()
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
    assert job['all_processes_closed'] and not job['descendants_terminated']
    built=read(out/'build-controller/result.json')
    assert built['complete'] and built['full_sdk_compiled'] and not built['models_executed']
    assert source_closure(sdk)==actual['source_before']
    state.update(complete=True,phase='compiled_native_acceptance_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
