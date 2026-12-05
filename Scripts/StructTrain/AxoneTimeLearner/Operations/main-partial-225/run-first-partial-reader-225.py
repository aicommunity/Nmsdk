"""Server-only first retained-prefix audit, after source hashes and unit checks."""
import ast,contextlib,hashlib,importlib.util,io,json,os,socket,subprocess,sys,traceback,uuid
from pathlib import Path
from types import SimpleNamespace
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0');SOURCE=CTL/'partial-p6-source225'
assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
def read(p):return json.loads(Path(p).read_bytes())
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
owner=CTL/'main-partial-225-owner-01';assert not owner.exists();owner.mkdir()
state=dict(kind='axone_first_partial_p6_reader_owner',finished=False,complete=False,models_executed=False)
def save():(owner/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    cfg=read(SOURCE/'protocol.json')
    assert cfg['kind']=='axone_retained_partial_main_p6_numeric_audit_protocol'
    for r in cfg['source_records']:
        raw=(SOURCE/r['name']).read_bytes()
        assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
        ast.parse(raw,filename=r['name'])
    q=subprocess.run([sys.executable,'-I','-S','-B',str(SOURCE/'test_partial_main_evaluation_audit.py')],capture_output=True,creationflags=0x08000000)
    (owner/'tests.stdout.log').write_bytes(q.stdout);(owner/'tests.stderr.log').write_bytes(q.stderr)
    assert q.returncode==0 and b'Ran 10 tests' in q.stderr and b'OK' in q.stderr
    state.update(source_hashes_verified=True,syntax_files=len(cfg['source_records']),unit_tests_passed=10);save()
    inventory=read(cfg['original_inventory']);case=inventory['cases'][0]['case_id']
    name='retained-main-p6-225-000-01';output=DATA/'Experiments'/name
    pool=DiskCapacity(cfg['capacity_registry'])
    ticket_path=pool.reserve(name,case,cfg['source_commit'],cfg['per_reader_primary_bytes'],str(uuid.uuid4()),purpose='analysis')
    ticket=read(ticket_path);state['ticket_path']=str(ticket_path);save()
    with OwnedWorker(python=sys.executable,entry=SOURCE/'Read-Server15RetainedMainP6Windows.py',
        arguments=['--ordinal','0','--output',str(output)],output=DATA/'Reviews'/name,
        memory_bytes=cfg['per_reader_memory_bytes'],maximum_processes=8,maximum_wall_seconds=cfg['per_reader_wall_seconds'])as worker:
        job=worker.wait()
    state['reader_job']=job;save();assert job['all_processes_closed']
    seal=load('partial_sealer',SOURCE/'Seal-Server15Attempt.py')
    with contextlib.redirect_stdout(io.StringIO()):
        seal.seal(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=output,role='analysis',seal_id=name,
            maximum_bytes=cfg['per_reader_primary_bytes'],maximum_files=10000))
        pointer=DATA/'Seals'/name/'pointer.archive.json'
        seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,
            maximum_bytes=cfg['per_reader_primary_bytes'],maximum_files=10000))
    state['capacity_commit']=pool.commit_analysis_closed(ticket['token'],read(pointer),job)
    result=read(output/'result.json');state.update(pointer=str(pointer),analysis_complete=result['analysis_complete'])
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and not job['descendants_terminated']
    assert result['analysis_complete'];state['complete']=True
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)
