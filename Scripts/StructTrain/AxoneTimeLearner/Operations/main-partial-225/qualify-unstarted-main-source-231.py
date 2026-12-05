"""Server tests plus exact config generation; never claim or execute Native."""
import ast,hashlib,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=CTL/'unstarted-main231-source-01';out=CTL/'unstarted-main231-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
state=dict(kind='axone_unstarted_main_source_qualification',finished=False,complete=False,models_executed=False)
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and all(v['status']==''for v in before.values())
    manifest=read(SOURCE/'source.json');pack=CTL/'231-root-01.pack'
    assert hashlib.sha256(pack.read_bytes()).hexdigest()==manifest['transport_pack_sha256']
    with pack.open('rb')as stream:
        imported=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner','index-pack','--stdin'],
            stdin=stream,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    assert imported.returncode==0,imported.stderr.decode(errors='replace')
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw,filename=r['name'])
    name='test_peer_main_evaluation.py';folder=DATA/'Reviews/unstarted231-scope-tests-01'
    with OwnedWorker(python=sys.executable,entry=SOURCE/name,arguments=[],output=folder,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=300)as worker:job=worker.wait()
    state['test_owned_job']=job;save();assert natural(job)
    text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text);assert count and 'OK'in text and 'skipped='not in text
    state['tests_passed']=int(count[1]);save()
    generated=CTL/'unstarted-main231-source-generation-01'
    with OwnedWorker(python=sys.executable,entry=SOURCE/'Prepare-Server15UnstartedMainSource.py',
        arguments=['--producer-root',manifest['producer_source_commit'],'--output',str(generated)],
        output=DATA/'Reviews/unstarted231-source-generation-job-01',memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=900)as worker:job=worker.wait()
    state['generator_owned_job']=job;save();assert natural(job)
    result=read(generated/'result.json');assert result['complete']and result['generated_conditions']==250 and not result['models_executed']and not result['claims_created']
    assert source_closure(SDK)==before
    state.update(complete=True,producer_source_commit=manifest['producer_source_commit'],source_files=len(manifest['files']),
        compiled_source_unchanged=True,generated_conditions=250,generated_groups=25,generation_result=str(generated/'result.json'),scientific_execution_authorized=False)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
