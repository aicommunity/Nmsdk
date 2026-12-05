"""Server source checks and an actual read-only legacy handoff; no claims."""
import ast,hashlib,importlib.util,json,os,re,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SOURCE=CTL/'peer-main232-source-01';out=CTL/'peer-main232-source-qualification-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)]
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
state=dict(kind='axone_central_peer_main_source_qualification',finished=False,complete=False,models_executed=False,tests=[])
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and all(v['status']==''for v in before.values())
    manifest=read(SOURCE/'source.json')
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
        if r['name'].endswith('.py'):ast.parse(raw,filename=r['name'])
    for name in ('Prepare-Server15PeerMainDispatch.py','Finalize-Server15PeerMainGroup.py','Read-Server15PeerMainPublication.py',
        'Read-Server15PeerMainLegacyHandoff.py','Run-AxonePeerMainEvaluationWorker.py','Run-AxonePeerMainEvaluationGroup.py'):
        spec=importlib.util.spec_from_file_location('central_peer_import_'+Path(name).stem.replace('-','_'),SOURCE/name)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    state['command_modules_imported_without_execution']=6;save()
    for name in ('test_peer_main_evaluation.py','test_peer_main_publication.py'):
        folder=DATA/'Reviews'/('central-peer232-'+Path(name).stem+'-01')
        with OwnedWorker(python=sys.executable,entry=SOURCE/name,arguments=[],output=folder,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=300)as worker:job=worker.wait()
        state['last_test_job']=job;save();assert natural(job)
        text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text);assert count and 'OK'in text and 'skipped='not in text
        state['tests'].append(dict(name=name,tests_passed=int(count[1]),closed_worker=job));save()
    handoff=CTL/'peer-main232-legacy-handoff-01'
    with OwnedWorker(python=sys.executable,entry=SOURCE/'Read-Server15PeerMainLegacyHandoff.py',arguments=['--output',str(handoff)],
        output=DATA/'Reviews/central-peer232-legacy-handoff-job-01',memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=900)as worker:job=worker.wait()
    state['legacy_handoff_owned_job']=job;save();assert natural(job)
    import peer_main_publication as pub
    actual=read(handoff/'result.json');pub.handoff_valid(actual)
    assert source_closure(SDK)==before
    state.update(complete=True,tests_passed=sum(r['tests_passed']for r in state['tests']),source_files=len(manifest['files']),
        producer_source_commit=manifest['producer_source_commit'],compiled_source_unchanged=True,legacy_handoff_result=str(handoff/'result.json'),
        scientific_execution_authorized=False,new_native_processes_started=0,primary_claims_created=0)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
