from pathlib import Path
import json,subprocess,shutil
b=Path('C:/Projects/TimeLearnerWorker');out=b/'jobs/windows-report-environment-a1'
result={'logs':{},'tools':[]}
for n in ('exception.json','venv.stdout','venv.stderr'):
 p=out/n
 if p.is_file():result['logs'][n]=p.read_text(encoding='utf-8',errors='replace')[-5000:]
for pattern in ('downloads/tools/python/*/python.exe','downloads/tools/*/uv.exe','downloads/*/uv.exe'):
 result['tools'].extend(str(p) for p in b.glob(pattern))
for name in ('py','uv'):
 path=shutil.which(name);result[name]=path
 if path and name=='py':
  p=subprocess.run([path,'-0p'],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20);result['python_inventory']=p.stdout+p.stderr
print(json.dumps(result))
