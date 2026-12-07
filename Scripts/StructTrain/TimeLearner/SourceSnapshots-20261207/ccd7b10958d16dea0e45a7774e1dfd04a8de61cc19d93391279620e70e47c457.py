from pathlib import Path
import os,sys,json
from concurrent.futures import ThreadPoolExecutor
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s14=r'''
from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');O=B/'jobs/win14-physical-snapshot-r6-closed-acceptance-20261202'
d={}
for n in ['native18-stderr.log','native18-stdout.log']:
 p=O/n
 if p.is_file():d[n]=p.read_text('utf8',errors='replace')[-6000:]
print(json.dumps(d))
'''
s8=r'''
from pathlib import Path
import json,hashlib,subprocess
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic-rs-quarter20k-group18000-cold-win8-20261202';q=json.loads((C/'request.json').read_bytes());p=Path(q['runtime']['path']);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==q['runtime']['sha256'];rt=json.loads(b);E=Path(rt['executable']['path']);test=E.parent/'Test_PulseLib_StorageComponents.exe'
def rec(p):
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return {'path':str(p),'size':p.stat().st_size,'sha256':h}
d={'runtime_reference':q['runtime'],'runtime':rt,'native_test_executable':rec(test)if test.is_file()else None,'actor':q['actor'],'actor_commit':q['actor_commit']}
S=Path(rt['windows_source_root']);d['test_source_blobs']={p:subprocess.check_output(['git','-C',str(S),'rev-parse','HEAD:'+p],creationflags=subprocess.CREATE_NO_WINDOW,text=True).strip()for p in ['Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp','Tests/Integration/Libraries/Test_PulseLib_ModelArchive.cpp','Tests/Integration/Libraries/Test_PulseLib_StorageProfiles.cpp','Tests/Integration/Libraries/Test_PulseLib_PhysicalModelData.cpp']}
print(json.dumps(d))
'''
with ThreadPoolExecutor(2) as pool:
 fs={n:pool.submit(remote,'Windows-acceptance-diagnostic-inputs-'+n+'-20261202',n,s,py=py,timeout=50)for n,s,py in [('14',s14,'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('8',s8,'C:/Python313/python.exe')]}
 for n,f in fs.items():
  try:
   d=f.result();(T/('tl-Windows-acceptance-diagnostic-inputs-'+n+'-20261202.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
   print(json.dumps({'host':n,**(d if n=='14'else {k:v for k,v in d.items()if k!='runtime'})},ensure_ascii=False))
  except Exception as e:print(json.dumps({'host':n,'error':repr(e)}))
