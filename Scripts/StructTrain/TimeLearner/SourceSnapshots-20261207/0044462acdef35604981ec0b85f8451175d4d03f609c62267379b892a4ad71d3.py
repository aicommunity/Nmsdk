from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,sqlite3,sys,importlib.util
B=Path('C:/Projects/TimeLearnerWorker');rows=[]
for p in list(B.glob('*.sqlite3'))+list(B.glob('*/*.sqlite3')):
 try:
  c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True);tables=[r[0]for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")];entry=dict(path=str(p),tables=tables)
  if 'metadata'in tables:entry['metadata']=[r for r in c.execute('SELECT * FROM metadata')if any('capacity'in str(v)or'policy'in str(v)for v in r)]
  if 'leases'in tables:entry['states']=list(c.execute('SELECT state,count(*)FROM leases GROUP BY state'))
  rows.append(entry);c.close()
 except Exception as e:rows.append(dict(path=str(p),error=repr(e)))
for name in ['matplotlib','PIL','numpy']:rows.append(dict(module=name,location=str(importlib.util.find_spec(name).origin)if importlib.util.find_spec(name)else None))
print(json.dumps(dict(python=sys.executable,registries=rows,actor_directories=[p.name for p in (B/'operators').iterdir()if p.is_dir()]if(B/'operators').is_dir()else[],source_directories=[p.name for p in B.glob('source*')if p.is_dir()])))
'''
print(json.dumps(remote('Win14-publication-plot-analysis-readiness-cycle8b-20261201','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=50)))
