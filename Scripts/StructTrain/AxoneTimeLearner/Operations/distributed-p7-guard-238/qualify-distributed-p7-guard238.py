"""Source and actual metadata checks only; P7 models remain disabled."""
import ast,contextlib,importlib.util,io,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'distributed-p7-guard238-source-01';out=CTL/'distributed-p7-guard238-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(OWN),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import distributed_main_completion as c
state=dict(kind='axone_distributed_p7_guard_source_qualification',finished=False,complete=False,models_executed=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);manifest=c.read(OWN/'source.json')
    for r in manifest['packs']:
        path=CTL/r['name'];assert c.record(path)=={k:r[k]for k in('bytes','sha256')}
        repo=Path(r'C:\Projects\nmsdk-axone-timelearner')/('Bin'if'bin'in r['name']else'')
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for r in manifest['files']:
        raw=(OWN/r['name']).read_bytes();assert c.record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')};ast.parse(raw,filename=r['name'])
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['producer_source_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert published==raw.replace(b'\r\n',b'\n')
    protocol_raw=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-distributed-compute-guard-source-v1.json'],creationflags=0x08000000)
    protocol=json.loads(protocol_raw);assert protocol['source_tests']==44 and protocol['models_executed']is False and protocol['runtime_execution_allowed']is False
    with OwnedWorker(python=sys.executable,entry=OWN/'run-source-suite238.py',arguments=[],output=DATA/'Reviews/distributed-p7-guard238-fortyfour-source-tests-01',
        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['test_owned_job']=job;save();assert c.natural(job)
    text=(DATA/'Reviews/distributed-p7-guard238-fortyfour-source-tests-01/stderr.log').read_text();assert re.search(r'Ran 44 tests',text)and 'OK'in text and 'skipped='not in text
    adapter=CTL/'qualified-science234-source-01/Seal-Server15Attempt.py'
    raw=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show','2d04f864c50668c291dc60a165a0fe94d2f7835a:Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'],creationflags=0x08000000)
    assert adapter.read_bytes().replace(b'\r\n',b'\n')==raw
    state['actual_input_adapter']=dict(path=str(adapter),producer_root='2d04f864c50668c291dc60a165a0fe94d2f7835a',**c.record(adapter))
    try:c.prerequisites()
    except ValueError as exc:assert str(exc)=='distributed_main_completion_full_main_queue_not_closed';state['actual_incomplete_main_matrix_rejected']=True
    else:raise AssertionError('live main matrix already closed; this negative fixture no longer applies')
    assert source_closure(SDK)==before
    state.update(complete=True,tests_passed=44,producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],
        compiled_source_unchanged=True,actual_full_p6_catalog_accepted=False,P7_composite_parent_binding_and_cpp_integration_accepted=False)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
