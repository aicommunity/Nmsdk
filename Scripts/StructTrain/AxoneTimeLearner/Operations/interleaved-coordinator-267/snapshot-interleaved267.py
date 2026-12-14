"""Bounded receipts for the accepted six-unit source projection; no model data."""
import hashlib,json,socket,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');OUT=C/'interleaved267-readback-01'
REVIEW=DATA/'Reviews/interleaved267-readback-01';sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def worker():
    state=dict(kind='axone_interleaved267_compact_evidence',complete=False,finished=False,models_executed=False,compiler_repeated=False)
    try:
        dest=OUT/'files';assert not dest.exists();dest.mkdir()
        pairs=[(C/'interleaved267-source-01/source.json','source-manifest01'),(C/'interleaved267-source-02/source.json','source-manifest02'),
            (C/'interleaved267-source-qualification-01/result.json','original-owner01'),
            (C/'interleaved267-source-qualification-01/qualification.json','original-qualification01'),
            (DATA/'Reviews/interleaved267-syntax-01/syntax.json','original-syntax01'),(DATA/'Reviews/interleaved267-syntax-01/result.json','original-job01'),
            (C/'interleaved267-source-qualification-02/result.json','original-owner02'),
            (C/'interleaved267-source-qualification-02/qualification.json','original-qualification02'),
            (DATA/'Reviews/interleaved267-syntax-02/syntax.json','completed-syntax02'),(DATA/'Reviews/interleaved267-syntax-02/result.json','original-job02'),
            (C/'interleaved267-auxiliary-observer-02/result.json','captured-auxiliaries02'),
            (C/'interleaved267-auxiliary-owner-02/result.json','observer-owner02'),
            (DATA/'Reviews/interleaved267-auxiliary-observer-02/result.json','observer-job02'),
            (C/'interleaved267-finite-source-01/source.json','finite-source'),(C/'interleaved267-finite-01/result.json','finite-owner'),
            (DATA/'Reviews/interleaved267-finite-01/verification.json','finite-acceptance'),(DATA/'Reviews/interleaved267-finite-01/result.json','finite-job'),
            (C/'cohort-foundations260-native-owner-01/result.json','native153-progress'),
            (C/'private-peer175266-native-owner-01/result.json','native175-progress'),
            (C/'peer-main-queue250-authority-n15-01/result.json','queue250-progress')]
        for path,label in pairs:
            read(path);raw=path.read_bytes();assert len(raw)<=1024**2;json.loads(raw)
            (dest/('interleaved267-'+label+'-01.json')).write_bytes(raw)
        accepted=read(DATA/'Reviews/interleaved267-finite-01/verification.json')
        assert accepted['complete']and accepted['finished']and accepted['source_files_verified']==610 and accepted['actual_translation_units_syntax_checked']==6
        assert natural(read(DATA/'Reviews/interleaved267-finite-01/result.json'))
        # Bind the independently launched query-only observer to its published
        # source as well; its actual physical bytes were checked before launch.
        entry=C/'observe-interleaved267-auxiliary02.py'
        git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
        published=subprocess.check_output([git,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',
            '36c0b8c29:Scripts/StructTrain/AxoneTimeLearner/Operations/interleaved-coordinator-267/observe-interleaved267-auxiliary02.py'],creationflags=0x08000000)
        assert entry.read_bytes().replace(b'\r\n',b'\n')==published
        save(dest/'interleaved267-observer-source-binding-01.json',dict(path=str(entry),**record(entry),published_source_verified=True,
            producer_commit_prefix='36c0b8c29',scope='Query-only auxiliary evidence, not a model or compiler rerun'))
        log=DATA/'NativeChecks/cohort-foundations153-1d437b4b-01/native-gate/process/stdout.log'
        with log.open('rb')as stream:
            stream.seek(max(0,log.stat().st_size-32768));tail=stream.read(32768).decode('utf-8').splitlines()[-12:]
        save(dest/'interleaved267-native153-excerpt-01.json',dict(path=str(log),observed_utc=datetime.now(timezone.utc).isoformat(),tail=tail,progress_only=True))
        state.update(complete=True,observed_utc=datetime.now(timezone.utc).isoformat(),source_files=610,actual_CPP_units=6,
            full_runtime_accepted=False,new_physical_tests_executed=0)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_interleaved267_snapshot_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=600)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['verification']=proof
        assert natural(job)and proof['complete']and proof['finished'];state['complete']=True
        for path,label in((REVIEW/'result.json','snapshot-job'),(REVIEW/'verification.json','snapshot-checks')):
            (OUT/'files'/('interleaved267-'+label+'-01.json')).write_bytes(path.read_bytes())
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state)
    if state['complete']:
        files=OUT/'files';(files/'interleaved267-snapshot-owner-01.json').write_bytes((OUT/'result.json').read_bytes())
        save(files/'transport-files.json',[dict(name=p.name,**record(p))for p in sorted(files.iterdir())])
        print(json.dumps(dict(manifest=record(files/'transport-files.json'))))
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
