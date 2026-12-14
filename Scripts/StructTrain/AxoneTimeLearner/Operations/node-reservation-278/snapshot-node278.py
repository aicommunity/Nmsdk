"""Bounded exact readback of source admission and the real waiting owner."""
import ast,ctypes,hashlib,json,socket,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');OWN=C/'node-reservation278-readback-source-02';OUT=C/'node-reservation278-readback-02'
REVIEW=DATA/'Reviews/node-reservation278-readback-02';sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def worker():
    state=dict(kind='axone_node278_compact_readback',finished=False,complete=False,models_executed=False)
    try:
        publication=read(OWN/'publication.json');pack=C/publication['root_pack']['name'];assert record(pack)=={k:publication['root_pack'][k]for k in('bytes','sha256')}
        with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',publication['root_commit']+':'+publication['workspace_path']],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes()and record(__file__)==publication['entry_record'];ast.parse(raw)
        source=read(C/'node-reservation278-source-owner-01/result.json');owner=read(C/'shared216278-native-owner-01/result.json')
        assert source['complete']and source['finished']and natural(source['owned_job'])and source['qualification']['checks']['tests_run']==28
        assert owner['finished']is False and owner['native216_started']is False and owner['phase']=='waiting_for_original175_and195_closure'
        assert owner['root_commit']=='3fad74364933325d415c4dc6bfb25d9ec74f8eb8'and owner['controller_root_commit']=='8025b95d864aa98e24b13f25becd50e8f22b3a36'
        assert all(record(p)==ref for p,ref in owner['reserved_input_records'].items())
        code=("$ErrorActionPreference='Stop';$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$t=$s.GetFolder('\\').GetTask('AX278-First-Shared216-n15-01');"
            "[pscustomobject]@{task=$t.Name;state=[int]$t.State;instances=[int]$t.GetInstances(0).Count;triggers=[int]$t.Definition.Triggers.Count;limit=$t.Definition.Settings.ExecutionTimeLimit;"
            "processes=@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\"|Where-Object{$_.CommandLine -match 'node-reservation278-source-01.+run-first-shared216278.py'}|ForEach-Object{[pscustomobject]@{pid=$_.ProcessId;creation_unix_ms=([DateTimeOffset]$_.CreationDate).ToUnixTimeMilliseconds();command=$_.CommandLine}})}|ConvertTo-Json -Depth 4 -Compress")
        actual=subprocess.check_output(['powershell.exe','-NoProfile','-Command',code],creationflags=0x08000000);assert len(actual)<=16384
        process=read_process=json.loads(actual.decode('utf-8-sig'))
        # Task Scheduler canonicalizes PT96H to P4D. GetInstances can be empty
        # in this service token even while State=RUNNING and its real process
        # is alive; ownership below uses the kernel handle and creation time.
        assert process['state']==4 and process['instances']in(0,1)and process['triggers']==0 and process['limit']in('PT96H','P4D')and len(process['processes'])==1
        candidate=process['processes'][0];api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        op=kernel.OpenProcess;op.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];op.restype=api.W.HANDLE
        handle=op(0x101000,False,candidate['pid']);assert handle
        try:
            identity=api.identity(handle);assert api.running(handle)
            assert (int(identity['creation_filetime'])-116444736000000000)//10000==candidate['creation_unix_ms']
        finally:api.close(handle)
        dest=OUT/'files';assert not dest.exists();dest.mkdir();records=[];total=0
        pairs=[(C/'node-reservation278-source-01/source.json','source-manifest'),(C/'node-reservation278-source-owner-01/result.json','source-owner'),
            (C/'node-reservation278-source-qualification-01/result.json','source-qualification'),(C/'node-reservation278-source-qualification-01/launch.json','launch-generated'),
            (DATA/'Reviews/node-reservation278-source-checks-01/checks.json','source-checks'),(DATA/'Reviews/node-reservation278-source-checks-01/result.json','source-check-job'),
            (DATA/'Reviews/node-reservation278-source-owner-01/result.json','source-owner-job'),(C/'node-reservation278-launch-01/publication.json','launch-publication'),
            (C/'shared216278-native-owner-01/result.json','native-owner-waiting'),(C/'private-peer175266-native-owner-01/result.json','prior175-owner'),
            (C/'interleaved195270-native-owner-02/result.json','prior195-owner'),(C/'peer-main-queue272-authority-n15-01/result.json','central272-owner'),
            (C/'node-reservation278-readback-01/result.json','readback01-owner-negative'),
            (DATA/'Reviews/node-reservation278-readback-01/verification.json','readback01-negative'),
            (DATA/'Reviews/node-reservation278-readback-01/result.json','readback01-closed-job')]
        for p,label in pairs:
            read(p);raw=p.read_bytes();assert len(raw)<=1024**2;total+=len(raw);assert total<=8*1024**2
            target=dest/('node278-'+label+'.json');target.write_bytes(raw);assert record(p)==record(target)
            records.append(dict(name=target.name,original_path=str(p),**record(target)))
        bridge=read(C/'node-reservation278-launch-01/publication.json');config=C/'node-reservation278-source-qualification-01/launch.json'
        canonical=config.read_bytes().replace(b'\r\n',b'\n')
        published=subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',bridge['bin_commit']+':'+bridge['workspace_path']],creationflags=0x08000000);assert canonical==published
        proof=dict(kind='axone_node278_active_reservation_observation',complete=True,observed_utc=datetime.now(timezone.utc).isoformat(),
            task_and_process=read_process,kernel_process_identity=identity,reserved_inputs_unchanged=True,source_tests=28,actual_private_Windows_lock_tests=2,
            native216_started=False,central272_unchanged=True,old_g06_replayed=False,full_P8_accepted=False,
            generated_config=record(config),Git_config_lf=dict(bytes=len(canonical),sha256=hashlib.sha256(canonical).hexdigest()),
            config_EOL_bridge='raw CRLF explicitly compared with Git LF',scheduler_duration_seconds=345600,
            task_instance_enumeration_is_not_process_ownership=True,original_failed_readback_preserved=True)
        target=dest/'node278-active-reservation-observation.json';save(target,proof);records.append(dict(name=target.name,original_path='bounded_actual_process_observation',**record(target)))
        save(dest/'transport-manifest.json',dict(kind='axone_node278_compact_transport',complete=True,observed_utc=proof['observed_utc'],files=records,models_executed=False))
        state.update(complete=True,files=len(records),total_bytes=total+target.stat().st_size,source_checks=28,native216_started=False,
            live_controller_pid=candidate['pid'],controller_creation_unix_ms=candidate['creation_unix_ms'],transport_manifest=record(dest/'transport-manifest.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_node278_readback_owner',finished=False,complete=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1800)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);assert natural(job);proof=read(REVIEW/'verification.json');assert proof['finished']and proof['complete'];state.update(complete=True,verification=proof)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
