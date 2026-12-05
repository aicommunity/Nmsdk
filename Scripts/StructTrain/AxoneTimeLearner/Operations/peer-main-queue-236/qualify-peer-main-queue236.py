"""Qualify scheduling against real source/archives, publish only a metadata plan."""
import ast,hashlib,importlib.util,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SCIENCE=CTL/'qualified-science234-source-01';OWN=CTL/'peer-main-queue236-source-01';out=CTL/'peer-main-queue236-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path[:0]=[str(OWN),str(SCIENCE),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import peer_main_queue as queue
import peer_main_evaluation as p
import peer_main_publication as pub
import qualified_axone_runtime as q
import config_git_publication as gitpub
state=dict(kind='axone_peer_main_queue_source_qualification',finished=False,complete=False,models_executed=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);manifest=q.read(OWN/'source.json');record=manifest['transport_pack'];pack=CTL/record['name'];assert q.record(pack)=={k:record[k]for k in('bytes','sha256')}
    with pack.open('rb')as f:
        imported=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner','index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    assert imported.returncode==0,imported.stderr.decode(errors='replace')
    for r in manifest['files']:
        raw=(OWN/r['name']).read_bytes();assert q.record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')};ast.parse(raw,filename=r['name'])
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['producer_source_commit']+':Scripts/StructTrain/AxoneTimeLearner/'+r['name']],creationflags=0x08000000)
        assert published==raw.replace(b'\r\n',b'\n')
    for name in ('Run-Server15PeerMainQueue.py','Run-AxonePeerMainQueueNode.py'):
        spec=importlib.util.spec_from_file_location('queue236_import_'+name.replace('-','_').replace('.','_'),OWN/name);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    with OwnedWorker(python=sys.executable,entry=OWN/'test_peer_main_queue.py',arguments=[],output=DATA/'Reviews/queue236-nine-source-tests-01',
        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['test_owned_job']=job;save();assert queue.natural(job)
    text=(DATA/'Reviews/queue236-nine-source-tests-01/stderr.log').read_text();assert re.search(r'Ran 9 tests',text)and 'OK'in text and 'skipped='not in text
    original=q.read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'));plan=queue.declaration(original)
    shared=EXCHANGE/'Control/peer-main-queue-v1';assert not shared.exists();shared.mkdir()
    for tag in queue.NODES.values():(shared/tag).mkdir()
    raw=(json.dumps(plan,indent=2)+'\n').encode();(shared/'plan.json').write_bytes(raw)
    initial=q.read(CTL/'qualified-science235-publication-01/result.json');assert initial['finished']and initial['complete']and initial['last_bin_commit']=='53577140463fa9ca89d03b2da68772e614bd0672'
    publication=gitpub.publish(GIT,Path(r'C:\Projects\nmsdk-axone-timelearner\Bin'),initial['last_bin_commit'],
        'refs/heads/work/axone_timelearner/236-main-peer-dispatch',{'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/peer-main-queue-v1/plan.json':raw},out/'plan.index',
        'Publish the unchanged25-group dynamic main P6 queue, excluding the old g00 and all scientific retries')
    state['plan_publication']=publication;save()
    with OwnedWorker(python=sys.executable,entry=OWN/'Run-AxonePeerMainQueueNode.py',arguments=['--probe-only','--output',str(CTL/'peer-main-queue236-node-n15-probe-01')],
        output=DATA/'Reviews/queue236-actual-node-probe-01',memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['probe_owned_job']=job;save();assert queue.natural(job)
    actual=q.read(CTL/'peer-main-queue236-node-n15-probe-01/result.json');assert actual['finished']and actual['complete']and not actual['models_executed_by_poller']and not actual['groups']
    spec=importlib.util.spec_from_file_location('queue236_actual_archive',SCIENCE/'Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    fingerprints={}
    for node in queue.NODES:
        context,metadata,numerical=pub.node_evidence(DATA,node,seal);fingerprints[node]=context['runtime']['runtime_fingerprint']
    assert source_closure(SDK)==before
    admission=dict(kind='axone_peer_main_queue_source_qualification',complete=True,models_executed=False,tests_passed=9,
        queue_source_commit=manifest['producer_source_commit'],scientific_producer_root=queue.SCIENCE_PRODUCER,
        plan_record=q.record(shared/'plan.json'),plan_bin_commit=publication['bin_commit'],runtime_fingerprints=fingerprints,
        actual_cpp33_and_one_plus_ten_for_each_node_verified=True,actual_node_probe_without_models=True,compiled_source_unchanged=True)
    with(shared/'source-qualification.json').open('x')as f:json.dump(admission,f,indent=2);f.write('\n')
    state.update(admission,finished=True)
except Exception:state.update(complete=False,error=traceback.format_exc())
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
