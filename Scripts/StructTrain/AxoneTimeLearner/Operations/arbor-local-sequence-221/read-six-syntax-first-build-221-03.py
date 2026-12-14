"""Read all six real compiler results, retain refused owner, start first full build."""
import hashlib,json,os,socket,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
root='1bbf1e8f7d68eeeb8c706ec76a2c1e3f14083cf3';sdk=Path(r'C:\Projects\nmsdk-axone-sdks\1bbf1e8f')
out=ctl/'arbor-local-sequence-build-221-owner-03'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(p.read_bytes())
def record(p):
    raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
state=dict(kind='axone_retained_observer_independent_syntax_first_full_build',root_commit=root,
    finished=False,complete=False,models_executed=False,syntax_repeated=False,build_repeated=False,
    original_failed_owner_preserved=True,phase='independent_six_compiler_results')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    owner=ctl/'arbor-local-sequence-build-221-owner-02/result.json';old=read(owner);job=old['syntax_owned_job']
    assert old['finished']and not old['complete']and old['root_commit']==root and 'build_owned_job'not in old
    assert job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']
    assert job['execution']=='descendants_remaining'and job['descendants_terminated']
    syntax_path=ctl/'arbor-syntax-221-01/result.json';syntax=read(syntax_path)
    assert syntax['finished']and syntax['complete']and syntax['root_commit']==root
    assert syntax['syntax_files_checked']==6 and len(syntax['commands'])==6
    assert syntax['source_unchanged']and syntax['context_source_unchanged']and not syntax['models_executed']
    assert not syntax['full_sdk_compiled']and not syntax['object_files_emitted_in_output']
    expected=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneLocalTraining.cpp',
        'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborManagedSequence.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborTrainingBinding.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborLocalSequence.cpp',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp']
    assert [r['workspace_path']for r in syntax['commands']]==expected
    for row in syntax['commands']:
        assert row['returncode']==0 and record(sdk/row['workspace_path'])==row['source']
    before=source_closure(sdk);assert before==syntax['source_before']
    assert source_closure(Path(r'C:\Projects\nmsdk-axone-sdks\feb4102c'))==syntax['context_source_before']
    assert record(Path(syntax['compiler']['path']))==syntax['compiler']
    for path in(Path(r'C:\Projects\nmsdk-axone-builds\1bbf1e8f-arbor-local-sequence-release-01'),
        data/'Runtime/1bbf1e8f-arbor-local-sequence-release-01',data/'Builds/build-arbor-local-sequence-1bbf1e8f-01',
        data/'Reviews/build-arbor-local-sequence-1bbf1e8f-01'):
        assert not path.exists(),'full_build_already_started'
    admission=dict(kind='axone_retained_observer_independent_syntax_admission',complete=True,root_commit=root,
        syntax_files_checked=6,compiler_returncodes=[0]*6,original_failed_owner_preserved=True,
        full_sdk_compiled=False,models_executed=False,native_tests_executed=False,
        original_syntax_owned_job=job,terminated_auxiliary_identity='unknown; no image attribution made',
        scope='Actual compiler results only; the supervisor result remains failed',
        evidence=[record(p)for p in(owner,syntax_path)])
    (out/'syntax-admission.json').write_text(json.dumps(admission,indent=2)+'\n')
    state['phase']='first_full_single_compiler_build';save()
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSequenceBuild.py',
        arguments=['--root-commit',root,'--family','local_sequence','--output',str(out/'build-controller')],
        output=data/'Reviews/build-arbor-local-sequence-1bbf1e8f-01',memory_bytes=6*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
    state['build_owned_job']=job;save()
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
    built=read(out/'build-controller/result.json')
    assert built['complete']and built['full_sdk_compiled']and not built['models_executed']and source_closure(sdk)==before
    state.update(complete=True,phase='compiled_native_115_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
