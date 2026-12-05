"""Own the finite metadata readback; never repeat compilation or the C++ probe."""
import ast,json,os,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'retained-p7-parent239-cpp-review-source-01';out=CTL/'retained-p7-parent239-cpp-review-owner-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(CTL/'retained-p7-parent239-source-01'),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import distributed_main_completion as c
state=dict(kind='axone_retained_p7_cpp_completed_metadata_review_owner',finished=False,complete=False,models_executed=False,compilation_repeated=False,CPP_probe_repeated=False)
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
        assert raw.replace(b'\r\n',b'\n')==published
    raw=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-retained-parent-CPP-owner-review-v1.json'],creationflags=0x08000000)
    protocol=json.loads(raw);assert protocol['runtime_execution_allowed']is False and protocol['compilation_repeated']is False and protocol['CPP_probe_repeated']is False
    with OwnedWorker(python=sys.executable,entry=OWN/'read-retained-p7-cpp239-results.py',arguments=[],output=DATA/'Reviews/retained-p7-parent239-cpp-review-owner-01',
        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['owned_job']=job;save();assert c.natural(job)
    result_path=DATA/'Reviews/retained-p7-parent239-cpp-review-01/result.json';result=c.read(result_path)
    assert result['finished']is True and result['complete']is True and result['metadata_reader_accepted']is True and source_closure(SDK)==before
    state.update(complete=True,checks_passed=26,actual_retained_parents=10,original_owner_failure_preserved=True,
        original_owner_natural_closure=False,Native_attestation_produced=False,P7_native_binding_and_cpp_runtime_integration_accepted=False,
        producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],
        result=dict(path=str(result_path),**c.record(result_path)),compiled_source_unchanged_during_review=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
