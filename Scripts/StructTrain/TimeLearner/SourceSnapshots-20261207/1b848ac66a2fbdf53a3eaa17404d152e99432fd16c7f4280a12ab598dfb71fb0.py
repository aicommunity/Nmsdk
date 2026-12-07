from tl_data4_ops_20261206 import *
for h in (17,14,4):
 c="""from pathlib import Path
import json,os,subprocess
B=Path(BASE);O=B/'maintenance/Data4Consolidation-20261206-a1';r={}
if HOST==17:
 p=O/'publish-M40-home-pack-a1';r={n:(p/n).read_text()[-2500:] for n in('result.json','failure.json')if(p/n).is_file()}
else:
 p=O/('windows-result-pack-a1'if HOST==14 else'linux-result-pack-a1');parts=sorted(p.glob('case-*'),key=lambda x:int(x.name.split('-')[-1]));last=parts[-1];r={'last':str(last),'last_files':[{ 'p':str(f.relative_to(last)),'b':f.stat().st_size}for f in last.rglob('*')if f.is_file()and f.name in('primary.tar.xz','result.json','bundle.json')]}
 if HOST==14:
  sysimport='';x=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process -Filter \\\"name='python.exe'\\\" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],capture_output=True,creationflags=0x08000000);r['processes']=x.stdout.decode(errors='replace');r['stderr']=x.stderr.decode(errors='replace')
print(json.dumps(r))
""".replace('BASE',repr(BASE[h])).replace('HOST',str(h))
 try:r=remote(h,c);save('tl-data4-publish-and-pack-detail-'+str(h)+'-20261206.json',r);print(h,json.dumps(r)[-3000:])
 except Exception as e:print(h,str(e)[-1200:])
