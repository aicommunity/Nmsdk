from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(p)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';n='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();out=b/'jobs/classic-policy4-third-pulse-eight-dn32';owner=json.loads((out/'process/owned-process.json').read_bytes());same=live(api,k,owner);r=dict(observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),owner=owner,same_owned_process_live=same)
if same:
 command="$p=Get-Process -Id 10444 -ErrorAction Stop;[pscustomobject]@{Id=$p.Id;CPU_seconds=$p.TotalProcessorTime.TotalSeconds;working_set_bytes=$p.WorkingSet64;private_bytes=$p.PrivateMemorySize64;start=$p.StartTime.ToUniversalTime().ToString('o')}|ConvertTo-Json -Compress"
 s=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW);r['telemetry_returncode']=s.returncode
 if s.returncode==0:r['telemetry']=json.loads(s.stdout.decode('utf-8-sig'))
 r['same_owned_process_still_live']=live(api,k,owner)
native=out/'native';r['native_directory_exists']=native.exists();r['native_files']=[dict(name=p.name,bytes=p.stat().st_size)for p in native.glob('*')if p.is_file()][:30]
for name in ['stdout.log','stderr.log']:
 p=out/'process'/name
 if p.is_file():
  with p.open('rb')as f:f.seek(max(0,p.stat().st_size-2000));r['native_'+name+'_tail']=f.read().decode(errors='replace')
print(json.dumps(r))