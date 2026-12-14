"""Qualify genuine retained P7 parent decoding, never the unfinished P7 runtime."""
import ast,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'retained-p7-parent239-source-01';out=CTL/'retained-p7-parent239-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(OWN),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import distributed_main_completion as c
state=dict(kind='axone_retained_p7_parent_source_qualification',finished=False,complete=False,models_executed=False)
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
    raw=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-retained-parent-source-v1.json'],creationflags=0x08000000)
    protocol=json.loads(raw);assert protocol['pure_source_tests']==58 and protocol['models_executed']is False and protocol['runtime_execution_allowed']is False
    adapter=CTL/'qualified-science234-source-01/Seal-Server15Attempt.py'
    published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show','2d04f864c50668c291dc60a165a0fe94d2f7835a:Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'],creationflags=0x08000000)
    assert adapter.read_bytes().replace(b'\r\n',b'\n')==published
    for entry,label,wall in [('run-source-suite239.py','retained-p7-parent239-fiftyeight-source-tests-01',600),('audit-real-retained-p7-parents239.py','retained-p7-parent239-actual-owner-01',3600)]:
        with OwnedWorker(python=sys.executable,entry=OWN/entry,arguments=[],output=DATA/'Reviews'/label,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=wall)as worker:job=worker.wait()
        state[label]=job;save();assert c.natural(job)
    text=(DATA/'Reviews/retained-p7-parent239-fiftyeight-source-tests-01/stderr.log').read_text();assert re.search(r'Ran 58 tests',text)and 'OK'in text and 'skipped='not in text
    actual_path=DATA/'Reviews/retained-p7-parent239-actual-01/result.json';actual=c.read(actual_path)
    assert actual['finished']is True and actual['complete']is True and actual['full_archive_inventories_verified']is True and len(actual['cases'])==10
    assert source_closure(SDK)==before
    state.update(complete=True,tests_passed=58,actual_retained_parents=10,actual_parent_readback=dict(path=str(actual_path),**c.record(actual_path)),
        producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],compiled_source_unchanged=True,
        actual_full_p6_catalog_accepted=False,P7_native_binding_and_cpp_integration_accepted=False)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
