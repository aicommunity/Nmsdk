"""One fresh P8 build, admitted only after the actual AX218 syntax job closes."""
import ast
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

ctl=Path(r'C:\Projects\nmsdk-axone-control')
data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
root='feb4102c24bcf19c7a0c8f394fa6ccb074c4a3f7'
sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
out=ctl/'arbor-local-sequence-build-218-owner-01'
assert not out.exists()
out.mkdir()
state=dict(kind='axone_arbor_local_sequence_build_owner',root_commit=root,
           finished=False,complete=False,models_executed=False,compiler_jobs=1,
           phase='waiting_for_actual_syntax_job')
def save(): (out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
    assert job['all_processes_closed'] and not job['descendants_terminated']
save()
try:
    deadline=time.monotonic()+1800
    while True:
        prior=ctl/'arbor-local-sequence-syntax-218-owner-01/result.json'
        try: owner=json.loads(prior.read_bytes())
        except (FileNotFoundError,json.JSONDecodeError): owner={}
        if owner.get('finished'):
            assert owner['root_commit']==root and owner['complete'], 'prior_syntax_not_accepted'
            natural(owner['prepare_owned_job']);natural(owner['syntax_owned_job'])
            break
        assert time.monotonic()<deadline, 'prior_syntax_wait_expired'
        time.sleep(10)
    actual=json.loads((ctl/'arbor-syntax-218-01/result.json').read_bytes())
    assert actual['complete'] and actual['syntax_files_checked']==2
    assert actual['source_unchanged'] and actual['context_source_unchanged']
    assert not actual['models_executed'] and not actual['full_sdk_compiled']
    old=json.loads((ctl/'arbor-local-sequence-build-214-owner-01/result.json').read_bytes())
    assert old['finished'] and not old['complete'] and old['build_owned_job']['all_processes_closed']
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
    sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    before=source_closure(sdk)
    assert before['root']['head']==root and all(v['status']=='' for v in before.values())
    entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSequenceBuild.py'
    ast.parse(entry.read_bytes())
    raw=subprocess.check_output([git,'-C',str(sdk),'show',root+':Scripts/StructTrain/AxoneTimeLearner/'+entry.name],creationflags=0x08000000)
    assert raw==entry.read_bytes().replace(b'\r\n',b'\n')
    state['phase']='actual_single_compiler_build';save()
    with OwnedWorker(python=sys.executable,entry=entry,
        arguments=['--root-commit',root,'--family','local_sequence','--output',str(out/'build-controller')],
        output=data/'Reviews/build-arbor-local-sequence-feb4102c-01',memory_bytes=6*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*3600) as worker:job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    actual=json.loads((out/'build-controller/result.json').read_bytes())
    assert actual['complete'] and actual['full_sdk_compiled'] and not actual['models_executed']
    assert source_closure(sdk)==before
    state.update(complete=True,phase='compiled_native_acceptance_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
