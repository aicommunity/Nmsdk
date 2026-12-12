"""Read exact retained job configurations on Worker4 under a positive Main."""
import sys,subprocess,json
from pathlib import Path
sys.dont_write_bytecode=True
code='''import json,sys,hashlib
from pathlib import Path
B=Path('/home/user/dendr-timelearner2');S=B/'sdk/historical-python-support-20261207-a1';H=Path('/home/user/Nmsdk-experiments');M=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work');O=B/'readbacks/short20k-paired-configuration-20261212-a3';assert not O.exists();O.mkdir();sys.path.insert(0,str(M/'sdk/short20k-sdk-20261212-a1'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
from Scripts.StructTrain.TimeLearner.native_evidence import load
old=B/'readbacks/closed-2k-source-batch-worker4-20261212-a1/1/restored/controller/cases/train/native';new=M/'readbacks/short20k-reference-screen-b1-20261212-a4/cases/short20k-ref-classic-ns-c1000pf-d25/references-native';main=Reservations.open_existing(H/'resource-reservations.sqlite3');lease=main.reserve('dtl2-short20k-paired-configuration-20261212-a3',[dict(path=str(p),access=a) for p,a in ((old,'read'),(new,'read'),(S,'read'),(O,'write'))],ttl_seconds=600,demands=dict(memory_bytes=2*1024**3,disk_bytes=32*1024**2,slots=1))
def read(p):
 assert p.stat().st_size<2*1024**2;raw=p.read_bytes()
 with artifact_scope(p.parent):value=load(p)
 return value,dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def diff(a,b,path=''):
 if type(a)!=type(b):return [dict(path=path,old=a,new=b)]
 if isinstance(a,dict):
  rows=[]
  for k in sorted(set(a)|set(b)):
   rows+=diff(a.get(k),b.get(k),path+'/'+k)
  return rows
 if isinstance(a,list):
  if len(a)!=len(b):return [dict(path=path,old=a,new=b)]
  return [r for i,(x,y) in enumerate(zip(a,b)) for r in diff(x,y,path+'/'+str(i))]
 return [] if a==b else [dict(path=path,old=a,new=b)]
try:
 first,first_record=read(old/'job.json');second,second_record=read(new/'job.json');a=first.get('job',first)['configuration'];b=second.get('job',second)['configuration'];assert a['model']['frequency_hz']==2000 and b['model']['frequency_hz']==20000
 result=dict(kind='dendr_timelearner2_short20k_exact_paired_job_configuration',schema_version=1,execution='completed',validity='valid',source_jobs=[first_record,second_record],old_configuration=a,new_configuration=b,differences=diff(a,b),model_differences=diff(a['model'],b['model']),Native_calls=0,new_scientific_windows=0,positive_owned_Main=True,source_unchanged=read(old/'job.json')[1]==first_record and read(new/'job.json')[1]==second_record)
finally:main.release(lease['token'],note='Exact paired configurations compared; no Native/model windows')
(O/'terminal.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.4','python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;p=Path(__file__).with_name('paired-configuration.json');p.write_bytes((json.dumps(json.loads(r.stdout),indent=2)+'\n').encode());v=json.loads(r.stdout);print(json.dumps(dict(model_differences=v['model_differences'],differences=v['differences']),indent=2))
