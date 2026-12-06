"""Bounded compact evidence for source checks, completed artifacts and the waiter."""
import hashlib,json,socket,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');OUT=C/'private-peer266-readback-01'
REVIEW=DATA/'Reviews/private-peer266-readback-01';sys.path[:0]=[str(SDK)]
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
    state=dict(kind='axone_private_peer266_bounded_evidence',complete=False,finished=False,models_executed=False)
    try:
        dest=OUT/'files';assert not dest.exists();dest.mkdir()
        pairs=[(C/'private-peer-native266-source-01/source.json','source-manifest'),
            (C/'private-peer-native266-source-envelope-01/result.json','source-envelope'),
            (DATA/'Reviews/private-peer-native266-source-envelope-01/result.json','source-envelope-job'),
            (C/'private-peer-native266-source-qualification-01/result.json','source-acceptance'),
            (DATA/'Reviews/private-peer-native266-source-checks-01/checks.json','source-checks'),
            (DATA/'Reviews/private-peer-native266-source-checks-01/result.json','source-checks-job'),
            (C/'private-peer175266-native-source-01/source.json','native-source-manifest'),
            (C/'private-peer175266-native-owner-01/result.json','native-owner-progress'),
            (DATA/'Reviews/private-peer175266-artifact-admission-01/verification.json','artifact-acceptance'),
            (DATA/'Reviews/private-peer175266-artifact-admission-01/result.json','artifact-job'),
            (C/'cohort-foundations260-native-owner-01/result.json','native153-progress')]
        for path,label in pairs:
            read(path);raw=path.read_bytes();assert len(raw)<=1024**2;json.loads(raw)
            (dest/('private-native266-'+label+'-01.json')).write_bytes(raw)
        assert read(DATA/'Reviews/private-peer175266-artifact-admission-01/verification.json')['complete']
        assert natural(read(DATA/'Reviews/private-peer175266-artifact-admission-01/result.json'))
        probe=r'''$ProgressPreference='SilentlyContinue';$ErrorActionPreference='Stop'
Get-CimInstance Win32_Process -Filter "Name='python.exe' OR ProcessId=3164"|Where-Object {$_.ProcessId -eq 3164 -or $_.CommandLine -like '*run-first-private-peer175266.py*'}|ForEach-Object {[pscustomobject]@{pid=$_.ProcessId;image=$_.ExecutablePath;command_line=$_.CommandLine;creation_utc=$_.CreationDate.ToUniversalTime().ToString('o');creation_unix_ms=([DateTimeOffset]$_.CreationDate).ToUnixTimeMilliseconds()}}|ConvertTo-Json -Compress'''
        completed=subprocess.run(['powershell.exe','-NoProfile','-Command',probe],capture_output=True,timeout=60,creationflags=0x08000000)
        assert completed.returncode==0,completed.stderr.decode(errors='replace')
        identities=json.loads(completed.stdout.decode('utf-8-sig'))
        save(dest/'private-native266-observed-processes-01.json',dict(observed_utc=datetime.now(timezone.utc).isoformat(),
            identities=identities,observation_only=True,original_native153_expected_creation_unix_ms=1796554629856))
        log=DATA/'NativeChecks/cohort-foundations153-1d437b4b-01/native-gate/process/stdout.log'
        with log.open('rb')as stream:
            stream.seek(max(0,log.stat().st_size-32768));tail=stream.read(32768).decode('utf-8',errors='strict').splitlines()[-16:]
        save(dest/'private-native266-native153-log-excerpt-01.json',dict(path=str(log),observed_utc=datetime.now(timezone.utc).isoformat(),
            tail=tail,progress_only=True,complete_test_attested=False))
        state.update(complete=True,observed_utc=datetime.now(timezone.utc).isoformat(),source_checks=20,
            completed_artifacts_accepted_without_rebuild=True,full175_completed=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_private_peer266_snapshot_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=600)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['verification']=proof
        assert natural(job)and proof['complete']and proof['finished'];state['complete']=True
        for path,label in((REVIEW/'result.json','snapshot-job'),(REVIEW/'verification.json','snapshot-checks')):
            (OUT/'files'/('private-native266-'+label+'-01.json')).write_bytes(path.read_bytes())
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state)
    if state['complete']:
        files=OUT/'files';(files/'private-native266-snapshot-owner-01.json').write_bytes((OUT/'result.json').read_bytes())
        save(files/'transport-files.json',[dict(name=p.name,**record(p))for p in sorted(files.iterdir())])
        print(json.dumps(dict(manifest=record(files/'transport-files.json'))))
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
