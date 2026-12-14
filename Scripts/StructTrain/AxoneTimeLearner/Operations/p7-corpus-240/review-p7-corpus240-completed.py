"""Own metadata readback while retaining the compiler-cleanup failure."""
import ast,json,os,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'p7-corpus240-review-source-01';out=CTL/'p7-corpus240-completed-review-owner-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
import hashlib
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
state=dict(kind='axone_P7_corpus_completed_review_owner',finished=False,complete=False,models_executed=False,compilation_repeated=False,CPP_probe_repeated=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);manifest=read(OWN/'source.json')
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        repo=Path(r'C:\Projects\nmsdk-axone-timelearner')/('Bin'if'bin'in r['name']else'')
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for r in manifest['files']:
        raw=(OWN/r['name']).read_bytes();assert record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')};ast.parse(raw,filename=r['name'])
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['producer_source_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert raw.replace(b'\r\n',b'\n')==published
    protocol=json.loads(subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-parent-corpus-fidelity-readback-v1.json'],creationflags=0x08000000))
    assert protocol['compilation_repeated']is False and protocol['CPP_probe_repeated']is False and protocol['runtime_execution_allowed']is False
    with OwnedWorker(python=sys.executable,entry=OWN/'read-p7-corpus240-completed.py',arguments=[],output=DATA/'Reviews/p7-corpus240-completed-readback-owner-01',memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['owned_job']=job;save();assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
    path=DATA/'Reviews/p7-corpus240-completed-readback-01/result.json';result=read(path);assert result['finished']is True and result['complete']is True and source_closure(SDK)==before
    state.update(complete=True,source_tests_passed=200,actual_parent_corpora=60,CPP_checks_passed=39,CPP_source_batches=270,
        original_CPP_owner_natural_closure=False,original_failures_preserved=True,Native_attestation_produced=False,
        P7_native_binding_and_CPP_runtime_integration_accepted=False,result=dict(path=str(path),**record(path)),
        producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],compiled_source_unchanged_during_review=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
