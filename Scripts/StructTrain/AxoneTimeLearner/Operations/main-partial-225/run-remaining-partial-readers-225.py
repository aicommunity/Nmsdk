"""Read the other nine retained prefixes, only after the first real audit passes."""
import ast,contextlib,hashlib,importlib.util,io,json,socket,sys,time,traceback,uuid
from pathlib import Path
from types import SimpleNamespace
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0');SOURCE=CTL/'partial-p6-source225'
assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
def read(p):return json.loads(Path(p).read_bytes())
owner=CTL/'remaining-main-partial-225-owner-01';assert not owner.exists();owner.mkdir()
state=dict(kind='axone_remaining_partial_p6_reader_owner',finished=False,complete=False,models_executed=False,
    original_failed_native_promoted=False,phase='waiting_for_first_complete_numeric_audit',readers=[])
def save():(owner/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def assert_natural(job):
    assert job['all_processes_closed'] and job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and not job['descendants_terminated']
save();live={}
try:
    cfg=read(SOURCE/'protocol.json')
    for r in cfg['source_records']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw)
    deadline=time.monotonic()+3*3600
    while True:
        first=read(CTL/'main-partial-225-owner-01/result.json')
        if first['finished']:break
        assert time.monotonic()<deadline,'first_reader_wait_limit';time.sleep(5)
    assert first['complete'] and first['analysis_complete'] and first['unit_tests_passed']==10
    assert_natural(first['reader_job'])
    seal_spec=importlib.util.spec_from_file_location('remaining_partial_sealer',SOURCE/'Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(seal_spec);seal_spec.loader.exec_module(seal)
    def verified(name):
        pointer=DATA/'Seals'/name/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,
            archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=cfg['per_reader_primary_bytes'],maximum_files=10000))
        return read(pointer)
    verified('retained-main-p6-225-000-01')
    inventory=read(cfg['original_inventory']);pool=DiskCapacity(cfg['capacity_registry']);pending=list(range(1,10));state['phase']='four_parallel_numeric_readers';save()
    while pending or live:
        while pending and len(live)<cfg['maximum_reader_processes']:
            ordinal=pending.pop(0);name=f'retained-main-p6-225-{ordinal:03d}-01';case=inventory['cases'][ordinal]['case_id']
            output=DATA/'Experiments'/name;assert not output.exists() and not(DATA/'Seals'/name).exists()
            path=pool.reserve(name,case,cfg['source_commit'],cfg['per_reader_primary_bytes'],str(uuid.uuid4()),purpose='analysis')
            ticket=read(path)
            worker=OwnedWorker(python=sys.executable,entry=SOURCE/'Read-Server15RetainedMainP6Windows.py',
                arguments=['--ordinal',str(ordinal),'--output',str(output)],output=DATA/'Reviews'/name,
                memory_bytes=cfg['per_reader_memory_bytes'],maximum_processes=8,maximum_wall_seconds=cfg['per_reader_wall_seconds'])
            worker.__enter__();live[ordinal]=(worker,name,ticket)
            state['readers'].append(dict(ordinal=ordinal,attempt_id=name,finished=False,ticket_path=str(path)));save()
        for ordinal,(worker,name,ticket)in list(live.items()):
            job=worker.poll()
            if job is None:continue
            worker.__exit__(None,None,None);del live[ordinal]
            row=next(r for r in state['readers'] if r['ordinal']==ordinal);row.update(finished=True,reader_job=job);save()
            assert job['all_processes_closed']
            output=DATA/'Experiments'/name
            with contextlib.redirect_stdout(io.StringIO()):seal.seal(SimpleNamespace(data_root=DATA,
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=output,role='analysis',seal_id=name,
                maximum_bytes=cfg['per_reader_primary_bytes'],maximum_files=10000))
            pointer=verified(name);row['capacity_commit']=pool.commit_analysis_closed(ticket['token'],pointer,job);save()
            assert_natural(job);actual=read(output/'result.json');assert actual['analysis_complete']
            row.update(complete=True,actual_windows=actual['actual_windows'],missing_windows=len(actual['missing_windows']));save()
        if live:time.sleep(.5)
    rows=[read(DATA/'Experiments'/f'retained-main-p6-225-{i:03d}-01'/'result.json')for i in range(10)]
    assert all(r['analysis_complete'] and r['numeric_identity_audit_complete'] and not r['native_execution_verified'] and not r['complete_test_attested']for r in rows)
    state.update(complete=True,conditions=10,actual_windows=sum(r['actual_windows']for r in rows),
        actual_samples=sum(r['actual_samples']for r in rows),missing_windows=sum(len(r['missing_windows'])for r in rows))
except Exception:state['error']=traceback.format_exc()
finally:
    for ordinal,(worker,name,ticket)in live.items():
        job=worker.cancel();worker.__exit__(None,None,None)
        next(r for r in state['readers']if r['ordinal']==ordinal).update(cancelled_after_reader_failure=True,reader_job=job)
    state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)
