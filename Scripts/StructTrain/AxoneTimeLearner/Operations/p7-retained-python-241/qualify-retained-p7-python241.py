"""Qualify Python routes only; the scientific new mode and C++ remain closed."""
import ast,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'p7-retained-python241-source-01';out=CTL/'p7-retained-python241-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import hashlib
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
state=dict(kind='axone_retained_P7_Python_integration_qualification',finished=False,complete=False,models_executed=False,source_projection_is_not_compiled_SDK=True)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);review=read(CTL/'p7-corpus240-completed-review-owner-01/result.json');assert review['finished']is True and review['complete']is True and review['source_tests_passed']==200
    base=CTL/'p7-corpus240-qualification-01/source';base_manifest=read(CTL/'p7-corpus240-source-01/source.json');assert len(base_manifest['files'])==564
    for r in base_manifest['files']:assert record(base/r['projection_path'])=={k:r[k]for k in('bytes','sha256')}
    manifest=read(OWN/'source.json')
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')};repo=Path(r'C:\Projects\nmsdk-axone-timelearner')/('Bin'if'bin'in r['name']else'')
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    source=out/'source';shutil.copytree(base,source)
    for r in manifest['files']:
        raw=(OWN/r['name']).read_bytes();assert record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')};ast.parse(raw,filename=r['name'])
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['producer_source_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert raw.replace(b'\r\n',b'\n')==published;path=source/r['workspace_path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(published)
    protocol_path='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-retained-parent-python-integration-v1.json'
    raw=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',manifest['bin_commit']+':'+protocol_path],creationflags=0x08000000)
    protocol=json.loads(raw);assert protocol['source_tests_expected']==212 and protocol['runtime_execution_allowed']is False
    (source/'Bin'/protocol_path).write_bytes(raw)
    entry=source/'Scripts/StructTrain/AxoneTimeLearner/Operations/p7-retained-python-241/run-retained-p7-python241-tests.py'
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=DATA/'Reviews/p7-retained-python241-source-tests-01',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1200)as worker:job=worker.wait()
    state['owned_job']=job;save();assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
    result_path=DATA/'Reviews/p7-retained-python241-source-tests-01/source-tests.json';result=read(result_path)
    assert result['tests_expected']==result['tests_run']==212 and result['failures']==result['errors']==result['skipped']==0 and result['actual_incomplete_P6_gate_rejected']is True
    for r in base_manifest['files']:assert record(base/r['projection_path'])=={k:r[k]for k in('bytes','sha256')}
    assert source_closure(SDK)==before
    state.update(complete=True,source_tests_passed=212,actual_unclosed_main_P6_negative_gate_passed=True,
        producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],compiled_source_unchanged=True,original_source_projection_unchanged=True,
        P7_native_binding_and_CPP_runtime_integration_accepted=False,result=dict(path=str(result_path),**record(result_path)))
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
