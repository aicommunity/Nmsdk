from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys
sys.dont_write_bytecode=True;B=Path(CONFIG['base']);O=B/'jobs'/CONFIG['source'];R=B/'controls'/(CONFIG['recognition']+'-prepare');out={}
term=json.loads((O/'terminal.json').read_bytes());ex=json.loads((O/'train/native/execution.json').read_bytes());p=json.loads((O/'train/process/result.json').read_bytes());assert term['execution']=='completed'and term['all_Native_groups_closed']and p['execution']=='completed'and p['all_processes_closed']and p['runtime_provenance']=='loaded_files_captured'
out['source']=dict(training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],model_revision=ex['model_revision'],terminal=term)
for path in [R/'prepared-recognition.json',R/'bootstrap-failure.json',B/'jobs'/CONFIG['recognition']/'terminal.json']:
 if path.is_file():out[str(path)]=json.loads(path.read_bytes())
print(json.dumps(out))
'''
def one(ip):
 if ip=='14':b='C:/Projects/TimeLearnerWorker';j='Win14-inhibition-Classic-Rs-Gen-segei-20261203-r1';r='win14-inhibition-classicrs-segei-recognition-20261203-r1';py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'
 else:b='D:/Projects/TimeLearnerWorker';j='Win8-inhibition-Branch-Rs-Preinh2_5-both-20261203-r1';r='win8-inhibition-branchrs-preinh-both-recognition-20261203-r1';py='C:/Python313/python.exe -X utf8'
 out=remote('closed-Windows-two-source-'+ip,ip,'CONFIG='+repr(dict(base=b,source=j,recognition=r))+'\n'+s,py=py);(T/('tl-closed-Windows-two-source-'+ip+'-20261203.json')).write_text(json.dumps(out,indent=2)+'\n','utf8');return dict(ip=ip,source=out['source'],recognition_prepared=any(k.endswith('prepared-recognition.json')for k in out),failure={k:v for k,v in out.items()if k.endswith('bootstrap-failure.json')})
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,'14'),ex.submit(one,'8')]):
  try:print(json.dumps(f.result()),flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
