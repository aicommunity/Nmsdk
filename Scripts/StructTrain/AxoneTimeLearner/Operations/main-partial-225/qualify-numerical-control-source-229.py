"""Server source/import/guard checks only; never execute a physical control."""
import ast,hashlib,importlib.util,json,os,re,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf');SOURCE=CTL/'qualified-controls229-source-01';out=CTL/'qualified-controls229-source-qualification-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)]
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
state=dict(kind='axone_qualified_numerical_control_source_qualification',finished=False,complete=False,models_executed=False,tests=[])
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);assert before['root']['head']=='63e99adf89d52de7105113ad8878ad35d3f44142'and all(v['status']==''for v in before.values())
    manifest=read(SOURCE/'source.json')
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw,filename=r['name'])
    for name in ('Run-AxoneQualifiedRuntimeControl.py','Run-AxoneQualifiedRuntimeGroup.py','Prepare-Server15QualifiedRuntimeControls.py',
        'Finalize-Server15QualifiedRuntimeControls.py','Analyze-Server15QualifiedRuntimeAdmission.py'):
        spec=importlib.util.spec_from_file_location('qualified_import_'+Path(name).stem.replace('-','_'),SOURCE/name)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    state['command_modules_imported_without_execution']=5;save()
    for name in ('test_qualified_runtime_control.py','test_qualified_axone_runtime.py','test_retained_main_seal.py'):
        folder=DATA/'Reviews'/('qualified229-'+Path(name).stem+'-01')
        with OwnedWorker(python=sys.executable,entry=SOURCE/name,arguments=[],output=folder,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=300)as worker:job=worker.wait()
        state['last_test_job']=job;save()
        assert job['all_processes_closed']and job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and not job['descendants_terminated']
        text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text);assert count and 'OK'in text and 'skipped='not in text
        state['tests'].append(dict(name=name,tests_passed=int(count[1]),closed_worker=job));save()
    assert source_closure(SDK)==before
    state.update(complete=True,tests_passed=sum(r['tests_passed']for r in state['tests']),source_files=len(manifest['files']),
        producer_source_commit=manifest['producer_source_commit'],compiled_source_unchanged=True,scientific_execution_authorized=False,
        actual_numerical_control_windows_read=0)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
