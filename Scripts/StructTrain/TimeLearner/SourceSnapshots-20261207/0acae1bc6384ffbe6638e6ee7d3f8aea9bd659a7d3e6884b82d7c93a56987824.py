from pathlib import Path, PurePosixPath
import sys, json, hashlib, subprocess, shutil, tarfile, threading, time, traceback, os
q=json.loads(Path(sys.argv[1]).read_bytes());C=Path(__file__).resolve().parent
B=Path(q['base']);A=Path(q['actor']);AR=Path(q['archive_root']);W=Path(q['workspace']);O=B/'readbacks'/q['job_id'];cache=AR/q['cache_relative'];catalogue=AR/q['catalogue_relative']
assert not W.exists() and not O.exists() and not cache.exists() and not catalogue.exists()
assert subprocess.check_output(['git','-C',str(A),'rev-parse','HEAD'],text=True).strip()==q['actor_commit']
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import store, resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
W.mkdir(parents=True);O.mkdir();main=Reservations.open_existing(B/'resource-reservations.sqlite3');home=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3');lease=hl=None;stop=threading.Event();errors=[];thread=None
def write(path,value,root):return write_json_record(path,value,output_root=root)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def guard():
    assert not errors,errors
    assert shutil.disk_usage(AR).free>=8*1024**3,'archive_free_floor'
    assert shutil.disk_usage(W).free>=24*1024**3,'home_free_floor'
def heartbeat():
    while not stop.wait(10):
        try:
            guard();main.heartbeat(lease['token'],ttl_seconds=1200);home.heartbeat(hl['token'],ttl_seconds=1200)
        except BaseException as e:errors.append(str(e));return
try:
    assert shutil.disk_usage(AR).free>=8*1024**3+128*1024**2
    lease=main.reserve(q['job_id'],[dict(path=str(AR),access='write'),dict(path=str(C),access='read'),dict(path=str(A),access='read'),dict(path=str(O),access='write')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=128*1024**2))
    hl=home.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=256*1024**2))
    thread=threading.Thread(target=heartbeat,daemon=True);thread.start();guard()
    raw=sys.stdin.buffer.read(q['archive']['bytes']+1);assert len(raw)==q['archive']['bytes'] and hashlib.sha256(raw).hexdigest()==q['archive']['sha256']
    package=W/'TimeLearner-Algorithms-v7-final-r1.tar.xz'
    with package.open('xb')as f:f.write(raw)
    del raw
    with tarfile.open(package,'r:xz')as archive:
        members=archive.getmembers();names=[m.name for m in members];assert len(names)==len(set(names))==q['members']
        assert all(m.isfile()and 0<=m.size<=16*1024**2 and not PurePosixPath(m.name).is_absolute()and all(s not in ['.','..']for s in PurePosixPath(m.name).parts)and '\\'not in m.name and ':'not in m.name for m in members)
        assert sum(m.size for m in members)<=80*1024**2
        inventory=json.load(archive.extractfile('package-inventory.json'))
        assert set(names)==set(inventory['files'])|{'package-inventory.json'} and inventory['source_root']==q['source_root'] and inventory['all148_pages_visually_reviewed'] and inventory['figure_input_files']==48
        cache.mkdir(parents=True)
        for m in members:
            guard();blob=archive.extractfile(m).read();assert len(blob)==m.size
            if m.name!='package-inventory.json':assert inventory['files'][m.name]==dict(bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())
            target=cache/m.name;target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb')as f:f.write(blob)
            assert sha(target)==hashlib.sha256(blob).hexdigest()
    qa=json.loads((cache/'source/Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7/authoring-status-r6e-20261205.json').read_bytes())
    assert qa['all_pages_visually_reviewed'] and qa['current_total_pages']==148 and qa['scientific_text_review_complete']
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    documents=[]
    for z in inventory['documents']:
        out=dict(topology=z['topology'],pages=z['pages'],numbered_equations=z['numbered_equations'],figures=z['figures'])
        for kind in ['DOCX','PDF']:
            record=z[kind];path=cache/record['path'];assert sha(path)==record['sha256']and path.stat().st_size==record['bytes']
            guard();ref=store(path,AR);assert resolve(ref,AR).read_bytes()==path.read_bytes();out[kind]=ref;out[kind+'_cache']=str(path)
        documents.append(out)
    guard();primary=store(package,AR);assert sha(resolve(primary,AR))==q['archive']['sha256']
    assert sum(p.stat().st_size for p in cache.rglob('*')if p.is_file())<=80*1024**2
    guard()
    result=dict(kind='timelearner_algorithm_scientific_DOCX_v7_final_publication',schema_version=1,edition=7,release='final-r1',source_root=q['source_root'],source_catalogue_commit='8cfd89211ebdfaab2fb41f074057780ac9d5e6bd',documents=documents,complete_reproduction_package=primary,cache_root=str(cache),catalogue_relative=q['catalogue_relative'],package_members=q['members'],source_files_and_figures_rehashed=True,all_pages_visually_reviewed=True,total_pages=148,numbered_equations_per_document=15,GOST_scoped_layout_accepted=True,source_assets_archived=True,released=True,new_Native_calls=0,new_scientific_experiments=False,whole_plan_complete=False,control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),actor_commit=q['actor_commit'],archive_free_after=shutil.disk_usage(AR).free,outer_controller_mechanism='bounded_foreground_SSH_archive_publication_only_no_Native_execution')
    catalogue.parent.mkdir(parents=True,exist_ok=True);receipt=write(catalogue,result,AR)
    write(O/'result.json',dict(publication=result,catalogue_file=receipt['file']),B)
    print(json.dumps(dict(publication=result,catalogue_file=receipt['file'])),flush=True)
except BaseException:
    failure=dict(execution='failed',traceback=traceback.format_exc(),workspace=str(W),cache=str(cache),catalogue=str(catalogue),new_Native_calls=0)
    write(O/'failure.json',failure,B);raise
finally:
    stop.set()
    if thread:thread.join(timeout=12)
    if hl:home.release(hl['token'],note='Final scientific DOCX archive OS staging closed; all inputs retained.')
    if lease:main.release(lease['token'],note='Final scientific DOCX archive publication closed; no Native execution.')
