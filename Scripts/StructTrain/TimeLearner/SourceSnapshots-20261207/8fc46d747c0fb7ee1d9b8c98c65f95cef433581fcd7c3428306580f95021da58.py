from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path('D:/Projects/TimeLearnerWorker');O=B/'jobs/branch-ns-cpair-recognition-win8-20261201-r2'
ps=r"$first=@{};Get-Process NeuroModelerConsole -ErrorAction SilentlyContinue|ForEach-Object{$first[$_.Id]=$_.CPU};$start=Get-Date;Start-Sleep -Seconds 2;$elapsed=((Get-Date)-$start).TotalSeconds;@(Get-Process NeuroModelerConsole -ErrorAction SilentlyContinue|ForEach-Object{[pscustomobject]@{pid=$_.Id;cpu_seconds=$_.CPU;used_cores=if($first.ContainsKey($_.Id)){($_.CPU-$first[$_.Id])/$elapsed}else{$null};RAM=$_.WorkingSet64;private_bytes=$_.PrivateMemorySize64}})|ConvertTo-Json -Compress"
r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
if r.returncode:raise RuntimeError(r.stderr)
cases={}
for role in ['asymrm_c1nf','tau_h0_cquarter']:
 P=O/(role+'-baseline');N=P/'native';cases[role]=dict(trials_closed=len(list(N.glob('trial-*.json'))),execution_present=(N/'execution.json').is_file(),native_files=[p.name for p in N.glob('*.json')],stderr_tail=(P/'process/stderr.log').read_text('utf-8',errors='replace')[-600:]if(P/'process/stderr.log').is_file()else None)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),utilization=json.loads(r.stdout or '[]'),cases=cases)))
'''
print(json.dumps(remote('Win8-Ns-recognition-computation-progress-20261201','8',s,py='C:/Python313/python.exe -X utf8',timeout=60),ensure_ascii=False))
