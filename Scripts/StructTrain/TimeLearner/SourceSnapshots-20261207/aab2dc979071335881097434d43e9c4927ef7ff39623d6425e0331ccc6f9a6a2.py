from pathlib import Path
from datetime import datetime,timezone
import json,os,shutil,socket,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'queue.json').read_bytes());b=Path(d['base']);actor=Path(d['actor'])
sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.closed_primary_bundle import validate_manifest,verify_sources
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity
from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request,run
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(n,v):
    p=c/n
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(v):
    t=c/'queue-state.new';t.write_bytes((json.dumps(dict(observed_utc=datetime.now(timezone.utc).isoformat(),**v),indent=2)+'\n').encode());os.replace(t,c/'queue-state.json')
try:
    write('queue-owner.json',_identity(os.getpid()));start=time.monotonic();registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
    study=b/'readbacks'/d['study'];owner=json.loads((study/'dispatched.json').read_bytes())
    while True:
        assert not (c/'cancel.request').exists(),'collection_wait_cancelled'
        assert time.monotonic()-start<14400,'collection_wait_budget_exhausted'
        assert not (study/'exception.json').exists(),'recognition_failed_collect_with_explicit_negative_protocol_instead'
        done=study/'terminal.json';closed=False
        try:current=_identity(owner['pid']);closed=current!=owner
        except FileNotFoundError:closed=True
        if done.exists() and closed and registry.inspect()['reserved']['slots']==0:
            result=json.loads(done.read_bytes());assert result['execution']=='completed' and result['complete_source_history_audited']
            write('closed_recognition_boundary.json',dict(terminal=file_record(done),supervisor_closed=True,
                  original_Train_not_restarted=True));break
        state(dict(stage='waiting_for_existing_recognition_and_reservation_closure',supervisor_closed=closed,
              recognition_terminal_present=done.exists(),original_files_retained=True,scientific_verdict=None));time.sleep(20)
    assert shutil.disk_usage(b).free>=10*1024**3,'archive_disk_headroom'
    names=d['roots'];units=[]
    for name in names:
        folder=b/'readbacks'/name;assert folder.is_dir()
        for p in folder.rglob('owned-unit.json'):
            observed=inspect(p.parent);assert observed['all_processes_closed']
            units.append(dict(directory=str(p.parent),binding=observed['binding']))
    assert units
    state(dict(stage='inventorying_immutable_closed_Train_and_audit',original_files_retained=True,scientific_verdict=None))
    raw=snapshot(b/'readbacks',names);roots=[]
    for name in names:
        roots.append(dict(directory=str(b/'readbacks'/name),prefix=name,
            files={p:{k:r[k] for k in ('bytes','sha256')} for p,r in raw['regular'][name].items()},links=raw['links'][name]))
    manifest=dict(kind='timelearner_closed_primary_bundle',schema_version=1,base=str(b),roots=roots,
        closed_units=units,bounds=dict(maximum_file_bytes=2*1024**3,maximum_total_bytes=8*1024**3,
        maximum_archive_bytes=512*1024**2),scientific_verdict=None)
    validate_manifest(manifest);verify_sources(manifest);write('manifest.json',manifest)
    request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=d['job'],worker_host=socket.gethostname(),
        execution_root=str(b),tool_commit=d['source_head'],limits=dict(memory_bytes=2*1024**3,tasks=64,maximum_wall_seconds=5400),
        disk=dict(minimum_free_bytes=8*1024**3,maximum_output_bytes=768*1024**2),
        operation=dict(kind='closed-primary-bundle',manifest=dict(path=str(c/'manifest.json'),sha256=file_record(c/'manifest.json')['sha256'])))
    validate_request(request);write('request.json',request)
    def git(*a):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(c),*a],stderr=subprocess.PIPE).decode().strip()
    git('add','--','manifest.json','request.json','closed_recognition_boundary.json')
    git('commit','-qm','Freeze complete closed count Train and audit inventory before lossless collection')
    write('collection-request-commit.json',dict(commit=git('rev-parse','HEAD'),files=sum(len(r['files'])+len(r['links']) for r in roots),
        expanded_bytes=sum(v['bytes'] for r in roots for v in r['files'].values()),closed_units=len(units),scientific_verdict=None))
    state(dict(stage='lossless_collection_in_owned_bounded_process',original_files_retained=True,scientific_verdict=None))
    result=run(c/'request.json');assert result==0,'closed_Train_collection_failed'
    write('queue-terminal.json',dict(execution='completed',lossless_primary_collection_complete=True,
        original_files_retained=True,source_original_outcome_unchanged=True,central_publication_pending=True,
        output=str(b/'readbacks'/d['job']),scientific_verdict=None))
except BaseException as error:
    write('queue-exception.json',dict(reason=str(error),traceback=traceback.format_exc(),original_files_retained=True,scientific_verdict=None));raise
