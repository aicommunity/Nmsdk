"""Qualify only an observation successor; never replay a scientific process."""
import ast,hashlib,importlib.util,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SHARED=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');OWN=CTL/'queue-authority246-source-01';out=CTL/'queue-authority246-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert not out.exists();out.mkdir();os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','');sys.path[:0]=[str(OWN),str(CTL/'peer-main-queue236-source-01'),str(CTL/'qualified-science234-source-01'),str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import qualified_axone_runtime as q
state=dict(kind='axone_queue_authority_recovery_source_qualification',finished=False,complete=False,models_executed=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
save()
try:
    before=source_closure(SDK);manifest=q.read(OWN/'source.json')
    for r in manifest['packs']:
        path=CTL/r['name'];assert q.record(path)=={k:r[k]for k in('bytes','sha256')};repo=Path(r'C:\Projects\nmsdk-axone-timelearner')/r['repository_path']
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for r in manifest['files']:
        path=OWN/r['name'];assert q.record(path)=={k:r[k]for k in('bytes','sha256')}
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=r['name'])
        published=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['producer_source_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert path.read_bytes().replace(b'\r\n',b'\n')==published
    import queue_authority_recovery as recovery
    protocol=json.loads(subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-queue-authority-recovery-v1.json'],creationflags=0x08000000))
    assert protocol['source_tests_required']==9 and protocol['controller_only_recovery']is True and protocol['scientific_model_restarts_allowed']is False
    assert protocol['original_queue_source_commit']==recovery.QUEUE_SOURCE and protocol['scientific_producer_root']==recovery.SCIENCE_SOURCE
    original=CTL/'peer-main-queue236-source-01';original_manifest=q.read(original/'source.json')
    assert original_manifest['producer_source_commit']==recovery.QUEUE_SOURCE
    for r in original_manifest['files']:assert q.record(original/r['name'])=={k:r[k]for k in('bytes','sha256')}
    admission=q.read(SHARED/'source-qualification.json');plan=q.read(SHARED/'plan.json')
    assert admission['complete']and admission['tests_passed']==9 and admission['queue_source_commit']==recovery.QUEUE_SOURCE and admission['plan_record']==q.record(SHARED/'plan.json')
    predecessor=CTL/'peer-main-queue236-authority-n15-01/result.json';assert recovery.predecessor_valid(q.read(predecessor),plan)
    for tag in('n15','n14','n08'):
        assert not any(e.name.startswith('g')and e.name.endswith('.json')for e in os.scandir(SHARED/tag))
    claims=CTL/'main-peer-queue-executions-v1'
    assert not claims.exists()or not list(os.scandir(claims)),'unexpected_node_claim_before_bootstrap_handoff'
    with OwnedWorker(python=sys.executable,entry=OWN/'test_queue_authority_recovery.py',arguments=[],output=DATA/'Reviews/queue-authority246-nine-tests-01',
        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['test_owned_job']=job;save();assert natural(job)
    text=(DATA/'Reviews/queue-authority246-nine-tests-01/stderr.log').read_text();assert re.search(r'Ran 9 tests',text)and'OK'in text and'skipped='not in text
    fence=out/'fence.json'
    with(out/'fence.stdout.log').open('xb')as stdout,(out/'fence.stderr.log').open('xb')as stderr:
        done=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(OWN/'Test-QueueAuthority246Fence.ps1'),'-Output',str(fence)],stdout=stdout,stderr=stderr,creationflags=0x08000000)
    assert done.returncode==0 and q.read(fence)['complete']and source_closure(SDK)==before
    state.update(complete=True,tests_passed=9,actual_Windows_sharing_violation_and_recovery_tested=True,
        original_three_groups_preserved=True,no_new_dispatch_tickets_or_node_claims=True,compiled_source_unchanged=True,
        producer_source_commit=manifest['producer_source_commit'],predecessor_record=q.record(predecessor),fence_path=str(fence),
        original_queue_source_commit=recovery.QUEUE_SOURCE,scientific_producer_root=recovery.SCIENCE_SOURCE)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
