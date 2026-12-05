"""Admit completed build files, then actual bound admission and first P6 group."""
import argparse,importlib.util,json,os,shutil,subprocess,sys,traceback
from contextlib import redirect_stdout
import io
from pathlib import Path
from types import SimpleNamespace

ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
p=argparse.ArgumentParser();p.add_argument('--producer-root',required=True);args=p.parse_args()
config=dict(root='0e7b1271b5339578553c04e29d41995f4ad7f8fa',bin='552278c42bfce4ccde6b05bd70a5d0ba923fe7a6');root=config['root'];short=root[:8]
source=Path(r'C:\Projects\nmsdk-axone-sdks')/short;out=ctl/'bound-main-p6-artifacts-205-01/controller'
assert not out.exists();out.mkdir(parents=True)
sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bound_main_p6_artifacts as artifacts
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
import bind_main_axone_evaluation as binder
import generate_main_axone_evaluation_source as generator
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
git=binder.GIT;os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
state=dict(kind='axone_bound_main_p6_artifact_continuation',schema_version=1,root_commit=root,bin_commit=config['bin'],
           finished=False,complete=False,phase='source_preflight',training_repeated=False,
           accepted_3b_admission_repeated=False,main_p6_dispatch_requested=False,full_matrix_complete=False)
def read(path):return json.loads(Path(path).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
    assert job['all_processes_closed'] and not job['descendants_terminated']
save()
try:
    for name in (Path(__file__).name,'bound_main_p6_artifacts.py'):
        declared=subprocess.check_output([git,'-C',str(Path(r'C:\Projects\nmsdk-axone-timelearner')),'show',args.producer_root+':'+SCRIPTS+name],creationflags=0x08000000)
        assert declared==Path(__file__).with_name(name).read_bytes().replace(b'\r\n',b'\n'),'published producer changed'
    state['controller_producer_root']=args.producer_root
    before=source_closure(source)
    assert before['root']['head']==root and before['Bin']['head']==config['bin']
    assert all(v['status']==''for v in before.values())
    # Validate both new contracts before paying for compilation or Native.
    for name in ('P6-main-axone-evaluation-v3.json','P6-main-bound-admission-v1.json'):
        value=read(source/BASE/'protocols'/name)
        for r in value['source_records']:
            raw=(source/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            assert len(raw)==r['canonical_lf_bytes'] and binder.h.sha(raw)==r['canonical_lf_sha256'],r['workspace_path']
    (out/'source-before.json').write_text(json.dumps(before,indent=2)+'\n')
    state['compiled_artifact_readback']=artifacts.admit(before)
    state['build_repeated']=False;state['original_failed_build_owner_promoted']=False;save()
    original=data/'Runtime'/(short+'-main-p6-release-01');runtime=data/'Runtime'/(short+'-main-p6-projection-01')
    assert not runtime.exists()
    complete=inventory(original);excluded={k:v for k,v in complete.items()if k.startswith('Lib.CMake/')and k.lower().endswith('.lib')}
    selected={k:v for k,v in complete.items()if k not in excluded};assert excluded
    runtime.mkdir()
    for name in selected:
        target=runtime/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original/name,target)
    assert inventory(runtime)==selected and inventory(original)==complete
    (out/'runtime-projection.json').write_text(json.dumps(dict(original_directory=str(original),projection_directory=str(runtime),
        copied_files=selected,excluded_static_link_archives=excluded,all_remaining_files_byte_equal=True),indent=2)+'\n')
    cache=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-main-p6-release-01')/'CMakeCache.txt'
    attempt=data/'NativeChecks'/('main-evaluation-admission-full-'+short+'-01')
    assert not attempt.exists()
    state['phase']='actual_25_case_bound_sdk_admission';save()
    args=['--source-root',str(source),'--runtime',str(runtime),'--cache',str(cache),
        '--protocol',str(source/BASE/'protocols/P6-main-bound-admission-v1.json'),
        '--data-root',str(data),'--output',str(attempt),'--archive-id',binder.h.ARCHIVE,
        '--expected-root-commit',root,'--wall-seconds','1800','--memory-bytes',str(2*1024**3)]
    with OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'Run-Server15NativeGate.py',arguments=args,
        output=data/'Reviews'/('bound-main-p6-admission-'+short+'-01'),memory_bytes=3*1024**3,
        maximum_processes=16,maximum_wall_seconds=2100)as worker:job=worker.wait()
    state['bound_admission_owned_job']=job;save();natural(job)
    passed=read(attempt/'result.json')
    assert passed['complete'] and passed['native_checks_passed'] and passed['expected_cases']==25
    seal=binder.h.load('bound_main_p6_run_archive',source/SCRIPTS/'Seal-Server15Attempt.py')
    with redirect_stdout(io.StringIO()):
        seal.seal(SimpleNamespace(data_root=data,archive_id=binder.h.ARCHIVE,attempt=attempt,role='native',
            seal_id=attempt.name,maximum_bytes=256*1024**2,maximum_files=1000))
    pointer=data/'Seals'/attempt.name/'pointer.archive.json'
    admitted,proof=binder.declaration_admission(source,source,root,data,pointer,seal,generator)
    assert state['compiled_artifact_readback']['evidence']==[artifacts.record(r['path'])
        for r in state['compiled_artifact_readback']['evidence']],'original build evidence changed'
    state.update(bound_admission_pointer=str(pointer),bound_admission_manifest_sha256=admitted['manifest']['sha256'],
        bound_admission_readback=proof,phase='main_p6_matrix_26x10',main_p6_dispatch_requested=True);save()
    matrix_output=ctl/('main-evaluation-matrix-'+short+'-01')/'controller'
    args=['--source-root',str(source),'--data-root',str(data),'--runtime',str(runtime),'--cache',str(cache),
        '--output',str(matrix_output),'--plan',str(source/'Bin'/matrix.PLAN),
        '--root-commit',root,'--producer-root',root,'--plan-bin-commit',config['bin'],'--last-group','0']
    with OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'Run-Server15MainEvaluationMatrix.py',arguments=args,
        output=data/'Reviews'/('main-evaluation-matrix-'+short+'-01'),memory_bytes=28*1024**3,
        maximum_processes=64,maximum_wall_seconds=4*86400)as worker:job=worker.wait()
    state['matrix_owned_job']=job;save();natural(job)
    result=read(matrix_output/'result.json')
    assert result['finished'] and result['complete'] and result['full_matrix_complete'] is False
    assert result['native_finished']==[0]and result['readers_finished']==[0]
    after=source_closure(source);assert before==after
    (out/'source-after.json').write_text(json.dumps(after,indent=2)+'\n')
    state.update(complete=True,full_matrix_complete=False,completed_main_p6_groups=1,remaining_main_p6_groups=25,phase='first_main_p6_group_complete_remaining_25_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
