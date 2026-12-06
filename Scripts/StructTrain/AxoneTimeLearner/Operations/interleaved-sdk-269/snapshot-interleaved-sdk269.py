"""Bounded compact evidence for exact SDK preparation and first full195 build."""
import hashlib,json,re,socket,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');OUT=C/'interleaved-sdk269-readback-01'
REVIEW=DATA/'Reviews/interleaved-sdk269-readback-01';sys.path[:0]=[str(SDK)]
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
    state=dict(kind='axone_interleaved_sdk269_compact_snapshot',complete=False,finished=False,models_executed=False,clone_or_compiler_repeated=False)
    try:
        dest=OUT/'files';assert not dest.exists();dest.mkdir()
        pairs=[]
        for suffix in('01','02','03'):pairs.append((C/f'interleaved-sdk269-source-{suffix}/source.json','source'+suffix))
        for suffix in('01','02'):
            pairs += [(C/f'interleaved-sdk269-preflight-{suffix}/result.json','preflight-owner'+suffix),
                (DATA/f'Reviews/interleaved-sdk269-preflight-{suffix}/verification.json','preflight-checks'+suffix),
                (DATA/f'Reviews/interleaved-sdk269-preflight-{suffix}/result.json','preflight-job'+suffix)]
        pairs += [(C/'interleaved-sdk269-build-owner-01/result.json','original-owner01'),
            (C/'interleaved-sdk269-auxiliary-observer-01/result.json','original-observer01'),
            (C/'interleaved-sdk269-build-owner-02/result.json','original-owner02'),
            (DATA/'Reviews/interleaved-sdk269-preparation-02/verification.json','original-preparation02'),
            (DATA/'Reviews/interleaved-sdk269-preparation-02/result.json','original-preparation-job02'),
            (DATA/'Setup/prepare-axone-admission-732244a2-01/initialization.json','initializer-complete'),
            (DATA/'Reviews/prepare-axone-admission-732244a2-01/result.json','initializer-job'),
            (DATA/'Reviews/interleaved-sdk269-retained-admission-03/verification.json','retained-admission'),
            (DATA/'Reviews/interleaved-sdk269-retained-admission-03/result.json','retained-admission-job'),
            (C/'interleaved-sdk269-build-owner-03/result.json','build-progress'),
            (C/'interleaved-sdk269-build-owner-03/build-controller/result.json','build-controller-progress'),
            (C/'interleaved-sdk269-auxiliary-observer-03/result.json','observer-progress'),
            (C/'cohort-foundations260-native-owner-01/result.json','native153-owner'),
            (DATA/'NativeChecks/cohort-foundations153-1d437b4b-01/result.json','native153-gate'),
            (DATA/'NativeChecks/cohort-foundations153-1d437b4b-01/native-gate/process/result.json','native153-process'),
            (DATA/'Reviews/cohort-foundations153-1d437b4b-01/result.json','native153-owned-job'),
            (DATA/'Seals/cohort-foundations153-1d437b4b-01/pointer.archive.json','native153-pointer'),
            (C/'private-peer175266-native-owner-01/result.json','native175-progress'),
            (C/'peer-main-queue250-authority-n15-01/result.json','queue250-progress')]
        for path,label in pairs:
            read(path);raw=path.read_bytes();assert len(raw)<=1024**2;json.loads(raw)
            (dest/('interleaved-sdk269-'+label+'-01.json')).write_bytes(raw)
        accepted=read(DATA/'Reviews/interleaved-sdk269-retained-admission-03/verification.json')
        assert accepted['complete']and accepted['finished']and accepted['source_files_verified']==610 and accepted['unchanged_CPP_source_files']==609
        assert natural(read(DATA/'Reviews/interleaved-sdk269-retained-admission-03/result.json'))
        log=DATA/'NativeChecks/cohort-foundations153-1d437b4b-01/native-gate/process/stdout.log';assert log.stat().st_size<=1024**2
        text=log.read_text(encoding='utf-8');passed=re.findall(r'^\[\s*OK\s*\]\s+([^\s]+)\s+\(',text,re.M)
        save(dest/'interleaved-sdk269-native153-partial-summary-01.json',dict(stdout_record=record(log),completed_test_ids=passed,
            completed_test_count=len(passed),tail=text.splitlines()[-12:],full153_accepted=False,original_timeout_preserved=True))
        code=r'''$ProgressPreference='SilentlyContinue';Get-CimInstance Win32_Process -Filter "Name='cl.exe' OR Name='ninja.exe' OR Name='Test_PulseLib_StorageComponents.exe'"|Select-Object ProcessId,Name,ExecutablePath,@{n='creation_utc';e={$_.CreationDate.ToUniversalTime().ToString('o')}}|ConvertTo-Json -Compress'''
        done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,timeout=60,creationflags=0x08000000)
        assert done.returncode==0;identities=json.loads(done.stdout.decode('utf-8-sig'))
        save(dest/'interleaved-sdk269-observed-processes-01.json',dict(observed_utc=datetime.now(timezone.utc).isoformat(),identities=identities,observation_only=True))
        state.update(complete=True,observed_utc=datetime.now(timezone.utc).isoformat(),retained_SDK_admitted=True,
            source_files=610,physical_tests_declared=195,full_build_accepted=False,full_runtime195_accepted=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_interleaved_sdk269_snapshot_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=600)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['verification']=proof
        assert natural(job)and proof['complete']and proof['finished'];state['complete']=True
        for path,label in((REVIEW/'result.json','snapshot-job'),(REVIEW/'verification.json','snapshot-checks')):
            (OUT/'files'/('interleaved-sdk269-'+label+'-01.json')).write_bytes(path.read_bytes())
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state)
    if state['complete']:
        files=OUT/'files';(files/'interleaved-sdk269-snapshot-owner-01.json').write_bytes((OUT/'result.json').read_bytes())
        save(files/'transport-files.json',[dict(name=p.name,**record(p))for p in sorted(files.iterdir())])
        print(json.dumps(dict(manifest=record(files/'transport-files.json'))))
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
