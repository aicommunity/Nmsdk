from pathlib import Path
import sys,json,shutil,importlib.util,subprocess
b=Path('C:/Projects/TimeLearnerWorker')
out={'python':sys.executable,'version':sys.version,'free_bytes':shutil.disk_usage(b).free,'matplotlib':bool(importlib.util.find_spec('matplotlib')),'pillow':bool(importlib.util.find_spec('PIL')),'native_jobs':{}}
for name in ('windows-elder-native-baseline8-a1','windows-elder-fixed-threshold-a1','windows-elder-frozen-heldout4-a1','windows-elder-heldout-primary-a1'):
 p=b/'jobs'/name
 if p.is_dir():
  row={'entries':[x.name for x in p.iterdir()]}
  for n in ('terminal.json','result.json'):
   f=p/n
   if f.is_file() and f.stat().st_size<20000:row[n]=json.loads(f.read_bytes())
  out['native_jobs'][name]=row
print(json.dumps(out))
