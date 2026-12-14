"""Bounded compact evidence snapshot; keep full numeric ledgers on server E:."""
import hashlib,json,socket,sys,time,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');OUT=C/'main-g06-audit265-readback-01'
REVIEW=DATA/'Reviews/main-g06-audit265-readback-01';sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def worker():
    state=dict(kind='axone_g06_audit265_compact_snapshot',complete=False,finished=False,models_executed=False,numeric_audit_repeated=False)
    try:
        dest=OUT/'files';assert not dest.exists();dest.mkdir()
        pairs=[(C/'own-query265-source-01/identity-before.json','old-query-identity'),(C/'own-query265-recovery-01/result.json','old-query-closed'),
            (C/'g06-prefix265-source-01/source.json','source01'),(C/'g06-prefix265-source-02/source.json','source02'),
            (C/'g06-prefix265-source-03/source.json','source03'),(C/'g06-prefix265-source-04/source.json','source04'),
            (C/'g06-prefix265-owner-01/result.json','pre-numeric-refusal'),(C/'g06-prefix265-owner-02/result.json','original-numeric-owner'),
            (C/'g06-prefix265-owner-03/result.json','reader03-progress'),(C/'g06-prefix265-owner-04/result.json','reader04-progress'),
            (C/'g06-prefix265-finalize-source-01/source.json','finalization-source'),
            (C/'g06-prefix265-completed-finalization-01/result.json','completed-finalization-owner'),
            (DATA/'Reviews/main-g06-prefix265-completed-finalization-01/verification.json','completed-finalization-checks'),
            (DATA/'Reviews/main-g06-prefix265-completed-finalization-01/result.json','completed-finalization-job'),
            (DATA/'Seals/main-g06-prefix265-060-01/pointer.archive.json','pre-numeric-refusal-pointer'),
            (DATA/'Seals/main-g06-prefix265-060-02/pointer.archive.json','completed-numeric-pointer'),
            (C/'peer-main-queue250-authority-n15-01/result.json','queue250-progress'),
            (C/'cohort-foundations260-native-owner-01/result.json','native153-progress'),
            (C/'private-peer-sdk261-build-owner-02/result.json','sdk175-original-owner'),
            (C/'private-peer-sdk261-build-owner-02/build-controller/result.json','sdk175-build-complete'),
            (DATA/'Reviews/build-axone-admission-ce7def2e-01/result.json','sdk175-original-job'),
            (C/'private-peer-sdk261-auxiliary-observer-02/result.json','sdk175-auxiliary-observer')]
        rows=[]
        for path,label in pairs:
            for attempt in range(20):
                try:
                    raw=path.read_bytes();assert len(raw)<=1024**2;json.loads(raw);break
                except (OSError,json.JSONDecodeError):
                    if attempt==19:raise
                    time.sleep(.1)
            name='main-g06-265-'+label+'-01.json';(dest/name).write_bytes(raw)
            rows.append(dict(name=name,source_path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        value=read(DATA/'Experiments/main-g06-prefix265-060-02/result.json')
        keys=('case_id','ordinal','analysis_complete','actual_windows','actual_samples','calibration','original_runtime_provenance',
            'classifier_declared_in_original_lock','original_complete_sample_windows','original_actual_source_presentations',
            'original_indexed_windows','original_interrupted_window_samples','original_interrupted_window_saw_source','complete_test_attested',
            'native_execution_verified','classification_attested')
        summary={key:value.get(key)for key in keys};summary.update(full_result_record=record(DATA/'Experiments/main-g06-prefix265-060-02/result.json'),
            missing_windows=len(value['missing_windows']),first_missing=value['missing_windows'][0],full_numeric_ledger_exported_to_Git=False)
        name='main-g06-265-first-prefix-summary-01.json';save(dest/name,summary);rows.append(dict(name=name,**record(dest/name)))
        state.update(complete=True,observed_utc=datetime.now(timezone.utc).isoformat(),files=len(rows))
        save(dest/'transport-files.json',rows)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_g06_audit265_snapshot_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=3600)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['verification']=proof
        assert natural(job)and proof['complete']and proof['finished'];state['complete']=True
        for path,label in((OUT/'result.json','snapshot-owner'),(REVIEW/'result.json','snapshot-job'),(REVIEW/'verification.json','snapshot-checks')):
            # The final owner itself is copied after finished=True below.
            if label!='snapshot-owner':(OUT/'files'/('main-g06-265-'+label+'-01.json')).write_bytes(path.read_bytes())
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state)
    if state['complete']:
        files=OUT/'files';(files/'main-g06-265-snapshot-owner-01.json').write_bytes((OUT/'result.json').read_bytes())
        rows=[dict(name=p.name,**record(p))for p in sorted(files.iterdir())if p.name!='transport-files.json']
        save(files/'transport-files.json',rows)
        print(json.dumps(dict(files=len(rows),manifest=record(files/'transport-files.json'))))
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
