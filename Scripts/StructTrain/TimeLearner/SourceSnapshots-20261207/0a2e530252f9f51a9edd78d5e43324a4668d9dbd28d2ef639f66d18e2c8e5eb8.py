from pathlib import Path
import subprocess,os,json,base64,concurrent.futures
T=Path(os.environ['TEMP'])
s=r'''
$ErrorActionPreference='Stop'
$python=@(Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
$active=@(Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^(NeuroModeler.*|cmake|ninja|cl|link|MSBuild)\.exe$' } | Select-Object ProcessId,Name,ExecutablePath,CommandLine,CreationDate)
$roots=@()
foreach($p in @('C:\Projects\TimeLearnerWorker','D:\Projects\TimeLearnerWorker')){
 if(Test-Path -LiteralPath $p){$roots+=@{path=$p;children=@(Get-ChildItem -LiteralPath $p -Force | Select-Object Name,Mode,Length,LastWriteTime)}}
}
@{computer=$env:COMPUTERNAME;python=$python;active=$active;roots=$roots} | ConvertTo-Json -Depth 5 -Compress
'''
c=base64.b64encode(s.encode('utf-16le')).decode()
def one(h):
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.'+h,'powershell -NoProfile -NonInteractive -EncodedCommand '+c],capture_output=True,text=True,encoding='utf8',errors='replace',timeout=50)
 (T/('tl-cleanup-Windows-'+h+'-scoped-process-inventory-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 if p.returncode:return dict(host=h,error=p.stderr[-1000:])
 x=json.loads(p.stdout);return dict(host=h,python=x['python'],active=x['active'],roots=[dict(path=r['path'],children=len(r['children']),registries=[v['Name']for v in r['children']if'reservation'in v['Name']or'capacity'in v['Name']or'ledger'in v['Name']])for r in x['roots']])
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for x in pool.map(one,['8','14']):print(json.dumps(x,ensure_ascii=False),flush=True)
