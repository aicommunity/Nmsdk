"""Bounded supplement: closed prefix audits and forensic evidence, no model replay."""
import hashlib,json,socket,sys,time,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');OUT=C/'main-g06-audit265-readback-02'
REVIEW=DATA/'Reviews/main-g06-audit265-readback-02';sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2,'metadata_size_budget'
    for attempt in range(20):
        try:return json.loads(path.read_bytes())
        except (OSError,json.JSONDecodeError):
            if attempt==19:raise
            time.sleep(.1)
def record(path):
    path=Path(path)
    with path.open('rb')as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def worker():
    state=dict(kind='axone_g06_audit265_compact_supplement',complete=False,finished=False,models_executed=False,numeric_audit_repeated=False)
    try:
        dest=OUT/'files';assert not dest.exists();dest.mkdir()
        pairs=[(C/'g06-prefix265-source-05/source.json','source05'),
            (C/'g06-prefix265-owner-03/result.json','reader03-closed'),
            (C/'g06-prefix265-owner-04/result.json','reader04-rejected'),
            (C/'g06-prefix265-owner-05/result.json','reader05-closed'),
            (C/'g06-trace265-forensic-owner-01/result.json','forensic-owner'),
            (DATA/'Reviews/g06-trace265-forensic-01/verification.json','forensic-checks'),
            (DATA/'Reviews/g06-trace265-forensic-01/result.json','forensic-job'),
            (C/'peer-main-queue250-authority-n15-01/result.json','queue250-progress'),
            (C/'cohort-foundations260-native-owner-01/result.json','native153-progress'),
            (C/'peer-main-queue250-g04-finalizer-01/result.json','g04-closed')]
        for path,label in pairs:
            read(path);raw=path.read_bytes();assert len(raw)<=1024**2;json.loads(raw)
            (dest/('main-g06-265-'+label+'-02.json')).write_bytes(raw)
        cases=[]
        keys=('case_id','ordinal','analysis_complete','actual_windows','actual_samples','progress_windows','calibration',
            'original_runtime_provenance','classifier_declared_in_original_lock','original_complete_sample_windows',
            'original_actual_source_presentations','original_indexed_windows','original_interrupted_window_samples',
            'original_interrupted_window_saw_source','complete_test_attested','native_execution_verified','classification_attested','error')
        for ordinal in range(60,70):
            suffix='02'if ordinal==60 else'01';attempt=f'main-g06-prefix265-{ordinal:03d}-{suffix}'
            path=DATA/'Experiments'/attempt/'result.json';value=read(path)
            summary={key:value.get(key)for key in keys};summary.update(attempt=attempt,full_result_record=record(path),
                missing_windows=len(value.get('missing_windows',[])),first_missing=next(iter(value.get('missing_windows',[])),None),
                full_numeric_ledger_exported_to_Git=False)
            pointer=DATA/'Seals'/attempt/'pointer.archive.json';summary['pointer']=dict(path=str(pointer),**record(pointer))
            cases.append(summary)
        accepted=[r for r in cases if r['analysis_complete']is True]
        assert len(accepted)==9 and cases[2]['analysis_complete']is False
        summary=dict(kind='axone_g06_retained_audit265_summaries',cases=cases,accepted_prefixes=len(accepted),
            actual_windows=sum(r['actual_windows']for r in accepted),actual_samples=sum(r['actual_samples']for r in accepted),
            complete_main_conditions_added=0,complete_test_attested=False,native_execution_verified=False,classification_attested=False,
            models_executed=False,numeric_audit_repeated=False)
        save(dest/'main-g06-265-nine-prefix-summaries-02.json',summary)
        final=read(C/'peer-main-queue250-g04-finalizer-01/result.json');rows=final['cases']
        assert final['complete']and final['finished']and len(rows)==10 and all(r['reader_complete']and r['native_checks_passed']for r in rows)
        aggregate=dict(kind='axone_main_g04_numeric_aggregate',case_ids=[r['case_id']for r in rows],conditions=10,
            actual_windows=sum(r['actual_windows']for r in rows),actual_samples=sum(r['actual_samples']for r in rows),
            accepted_classifiers=sum(r['classifier_accepted_before_test']is True for r in rows),
            independent_counts={k:sum(r['independent_counts'][k]for r in rows)for k in('TP','FP','FN','TN','target_trials_with_outside_spikes')},
            finalizer_record=record(C/'peer-main-queue250-g04-finalizer-01/result.json'),models_executed=False)
        save(dest/'main-g06-265-g04-aggregate-02.json',aggregate)
        state.update(complete=True,observed_utc=datetime.now(timezone.utc).isoformat(),accepted_prefixes=9,
            actual_windows=summary['actual_windows'],actual_samples=summary['actual_samples'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_g06_audit265_supplement_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=3600)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['verification']=proof
        assert natural(job)and proof['complete']and proof['finished'];state['complete']=True
        for path,label in((REVIEW/'result.json','snapshot-job'),(REVIEW/'verification.json','snapshot-checks')):
            (OUT/'files'/('main-g06-265-'+label+'-02.json')).write_bytes(path.read_bytes())
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state)
    if state['complete']:
        files=OUT/'files';(files/'main-g06-265-snapshot-owner-02.json').write_bytes((OUT/'result.json').read_bytes())
        rows=[dict(name=p.name,**record(p))for p in sorted(files.iterdir())]
        save(files/'transport-files.json',rows)
        print(json.dumps(dict(files=len(rows),manifest=record(files/'transport-files.json'))))
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
