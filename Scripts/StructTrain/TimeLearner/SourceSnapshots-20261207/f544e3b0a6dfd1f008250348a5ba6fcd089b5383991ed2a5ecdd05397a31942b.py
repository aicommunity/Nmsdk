from pathlib import Path
import subprocess,os,json,base64,concurrent.futures
T=Path(os.environ['TEMP'])
s=r'''
$ErrorActionPreference='Stop'
$active=@(Get-CimInstance Win32_Process | Where-Object { ($_.Name -match '^(NeuroModeler.*|cmake|ninja|cl|link|MSBuild)\.exe$') -or (($_.Name -match '^python(w)?\.exe$') -and ($_.CommandLine -match 'TimeLearnerWorker')) } | Select-Object ProcessId,Name,ExecutablePath,CreationDate)
$tasks=@(Get-ScheduledTask | Where-Object { $_.TaskName -match 'TimeLearner|Nmsdk|Axone' } | ForEach-Object { $t=$_; $i=Get-ScheduledTaskInfo -TaskName $t.TaskName -TaskPath $t.TaskPath; @{name=$t.TaskName;state=[string]$t.State;next=[string]$i.NextRunTime;last=[string]$i.LastRunTime;result=$i.LastTaskResult;actions=@($t.Actions | Select-Object Execute,Arguments,WorkingDirectory)} })
@{active=$active;tasks=$tasks} | ConvertTo-Json -Depth 6 -Compress
'''
e=base64.b64encode(s.encode('utf-16le')).decode()
def one(h):
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.'+h,'powershell -NoProfile -NonInteractive -EncodedCommand '+e],capture_output=True,text=True,encoding='utf8',errors='replace',timeout=60)
 (T/('tl-cleanup-Windows-'+h+'-task-guard-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 if p.returncode:return dict(host=h,error=p.stderr[-1000:])
 x=json.loads(p.stdout);return dict(host=h,active=x['active'],tasks=len(x['tasks']),running=[t['name']for t in x['tasks']if t['state']=='Running'],future=[dict(name=t['name'],next=t['next'])for t in x['tasks']if t['next']])
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for x in pool.map(one,['8','14']):print(json.dumps(x),flush=True)
