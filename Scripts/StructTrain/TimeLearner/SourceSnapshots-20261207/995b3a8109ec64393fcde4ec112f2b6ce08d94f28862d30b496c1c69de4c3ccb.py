from pathlib import Path
import subprocess,os,json,base64,concurrent.futures
T=Path(os.environ['TEMP'])
s=r'''
$ErrorActionPreference='Stop'
$rows=@()
foreach($p in @('C:\Projects\TimeLearnerWorker','D:\Projects\TimeLearnerWorker','C:\Projects\Nmsdk','D:\Projects\Nmsdk','D:\tl')){
 if(Test-Path -LiteralPath $p){
  $children=@(Get-ChildItem -LiteralPath $p -Force | Select-Object Name,Mode,Length,LinkType,Target)
  $rows+=@{path=$p;children=$children}
 }
}
$native=@(Get-CimInstance Win32_Process -Filter "Name LIKE 'NeuroModeler%'" | Select-Object ProcessId,Name,ExecutablePath,CreationDate)
$drives=@(Get-PSDrive -PSProvider FileSystem | Select-Object Name,Root,Used,Free,DisplayRoot)
@{computer=$env:COMPUTERNAME;roots=$rows;native=$native;drives=$drives;read_only=$true} | ConvertTo-Json -Depth 6 -Compress
'''
c=base64.b64encode(s.encode('utf-16le')).decode()
def one(h):
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=2','-J','user@10.245.1.12','user@10.245.1.'+h,'powershell -NoProfile -NonInteractive -EncodedCommand '+c],capture_output=True,text=True,encoding='utf8',errors='replace',timeout=50)
 (T/('tl-cleanup-Windows-'+h+'-inventory-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 if p.returncode:return dict(host=h,returncode=p.returncode,error=p.stderr[-700:])
 x=json.loads(p.stdout);return dict(host=h,roots=[dict(path=r['path'],children=[c['Name']for c in r['children']][:30])for r in x['roots']],native=x['native'],read_only=True)
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for x in pool.map(one,['8','14']):print(json.dumps(x,ensure_ascii=False),flush=True)
