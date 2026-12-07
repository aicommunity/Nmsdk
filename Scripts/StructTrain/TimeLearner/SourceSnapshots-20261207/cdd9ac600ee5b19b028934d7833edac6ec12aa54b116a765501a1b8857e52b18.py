from tl_data4_ops_20261206 import *
def one(h):
 c='''from pathlib import Path
import json,sys,subprocess,shutil
B=Path(CFG);r={'disk_free':shutil.disk_usage(B).free}
if HOST==14:
 q=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',"Get-ScheduledTask | Where-Object { $_.TaskName -like '*Data4*' -or $_.TaskName -like '*TimeLearner*' } | ForEach-Object { $i = $_ | Get-ScheduledTaskInfo; [pscustomobject]@{name=$_.TaskName;state=[string]$_.State;result=$i.LastTaskResult} } | ConvertTo-Json -Compress"],capture_output=True);r['tasks']=q.stdout.decode(errors='replace');r['task_errors']=q.stderr.decode(errors='replace')
else:
 for rel in ['maintenance/Data4Consolidation-20261207-a1/remaining-support-files-a1','maintenance/Data4Consolidation-20261206-a1/catalogue-host14-closed-result-pack-a2','maintenance/Data4Consolidation-20261207-a1/final-global-physical-footprint-a1']:
  O=B/rel
  if O.exists():
   z={n:json.loads((O/n).read_bytes())for n in('result.json','failure.json','progress.json')if(O/n).is_file()};z['outputs']={str(p.relative_to(O)):p.stat().st_size for p in O.rglob('*')if p.is_file()and p.name in('primary.tar.xz','primary.tar.xz.pending','stderr.log')};r[rel]=z
print(json.dumps(r))
'''.replace('CFG',repr(BASE[h])).replace('HOST',str(h))
 return h,remote(h,c,timeout=60)
with concurrent.futures.ThreadPoolExecutor(3)as p:r=dict(p.map(one,[11,14,17]))
save('tl-data4-current-status-20261207-a3.json',r)
for h,z in r.items():print(h,json.dumps(z,ensure_ascii=False)[:4500])
