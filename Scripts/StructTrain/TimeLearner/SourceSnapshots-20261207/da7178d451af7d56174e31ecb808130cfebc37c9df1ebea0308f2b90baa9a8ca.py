from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime,shutil
B=Path('C:/Projects/TimeLearnerWorker');O=B/'jobs/console-parallel-1-2-4-7-win14-20261201'
ps=r"$first=@{};Get-Process NeuroModelerConsole -ErrorAction SilentlyContinue|ForEach-Object{$first[$_.Id]=$_.CPU};$start=Get-Date;Start-Sleep -Seconds 2;$elapsed=((Get-Date)-$start).TotalSeconds;$p=@(Get-Process NeuroModelerConsole -ErrorAction SilentlyContinue|ForEach-Object{[pscustomobject]@{pid=$_.Id;cpu_seconds=$_.CPU;used_cores=if($first.ContainsKey($_.Id)){($_.CPU-$first[$_.Id])/$elapsed}else{$null};RAM=$_.WorkingSet64;private_bytes=$_.PrivateMemorySize64}});$disk=@(Get-CimInstance Win32_PerfFormattedData_PerfDisk_LogicalDisk|Select-Object Name,CurrentDiskQueueLength,DiskBytesPersec,DiskReadsPersec,DiskWritesPersec,PercentIdleTime);$cpu=@(Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation|Where-Object Name -eq '_Total'|Select-Object Name,ProcessorFrequency,PercentProcessorPerformance,PercentProcessorTime);[pscustomobject]@{elapsed=$elapsed;processes=$p;disk=$disk;cpu=$cpu}|ConvertTo-Json -Depth 4 -Compress"
r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
if r.returncode:raise RuntimeError(r.stderr)
cases=[]
for p in O.glob('parallel-*/*/native'):
 cases.append(dict(directory=str(p),trial_files=len(list(p.glob('trial-*.json'))),execution_present=(p/'execution.json').is_file(),events_dir_exists=Path(str(p)+'.events-log').is_dir()))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),utilization=json.loads(r.stdout),cases=cases,output_bytes=sum(p.stat().st_size for p in O.rglob('*')if p.is_file()),disk_free=shutil.disk_usage(B).free)))
'''
print(json.dumps(remote('Win14-parallel-utilization-20261201','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),ensure_ascii=False))
