"""Published source, bounded compile and actual ten-case C++ metadata readback."""
import ast,json,os,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'retained-p7-parent239-cpp-source-01';out=CTL/'retained-p7-parent239-cpp-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(CTL/'retained-p7-parent239-source-01'),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import distributed_main_completion as c
state=dict(kind='axone_retained_p7_parent_cpp_qualification',finished=False,complete=False,models_executed=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    previous=c.read(CTL/'retained-p7-parent239-source-qualification-01/result.json');assert previous['finished']is True and previous['complete']is True and previous['tests_passed']==58 and previous['actual_retained_parents']==10
    before=source_closure(SDK);manifest=c.read(OWN/'source.json')
    for r in manifest['packs']:
        path=CTL/r['name'];assert c.record(path)=={k:r[k]for k in('bytes','sha256')}
        repo=Path(r'C:\Projects\nmsdk-axone-timelearner')/('Bin'if'bin'in r['name']else'')
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for r in manifest['files']:
        raw=(OWN/r['name']).read_bytes();assert c.record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')}
        if r['name'].endswith('.py'):ast.parse(raw,filename=r['name'])
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['producer_source_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert published==raw.replace(b'\r\n',b'\n');path=out/'source'/r['workspace_path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    raw=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-retained-parent-CPP-metadata-v1.json'],creationflags=0x08000000)
    protocol=json.loads(raw);assert protocol['expected_metadata_checks']==26 and protocol['runtime_execution_allowed']is False and protocol['models_created']==0
    with OwnedWorker(python=sys.executable,entry=OWN/'run-retained-p7-cpp239-worker.py',arguments=[],output=DATA/'Reviews/retained-p7-parent239-cpp-owner-01',
        memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=900)as worker:job=worker.wait()
    state['owned_job']=job;save();assert c.natural(job)
    result_path=DATA/'Reviews/retained-p7-parent239-cpp-01/result.json';result=c.read(result_path)
    assert result['finished']is True and result['complete']is True and result['checks_passed']==26 and result['actual_retained_parents']==10 and source_closure(SDK)==before
    state.update(complete=True,checks_passed=26,actual_retained_parents=10,result=dict(path=str(result_path),**c.record(result_path)),
        producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],compiled_source_unchanged=True,P7_native_binding_and_cpp_runtime_integration_accepted=False)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
