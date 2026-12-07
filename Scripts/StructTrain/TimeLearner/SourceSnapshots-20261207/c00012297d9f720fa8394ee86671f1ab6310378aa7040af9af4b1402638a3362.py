from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
q=json.loads((T/'tl-NativeBuilder-A3-current-external-source-refs-20261205.json').read_bytes());rows=[]
for name in('elder1','m40'):
 base='Reports/StructTrain/TimeLearner/s06-native-builder-'+name
 validation=q[base+'/validation.json']['value'];refs=[]
 for filename in('results.xml','runtime.json'):
  refs.append(dict(name=filename,reference=q[base+'/s06-builder-a3/'+filename+'.gz.archive.json']['value'],raw=validation['raw_files']['s06-builder-a3/'+filename]))
 rows.append(dict(host=name,refs=refs))
s='''from pathlib import Path
import gzip,hashlib,json,sys,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/timelearner-refactor/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.external_archive import resolve
A=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');rows=PAYLOAD;out=[]
for row in rows:
 v=dict(host=row['host'])
 for r in row['refs']:
  p=resolve(r['reference'],A);stored=p.read_bytes();raw=gzip.decompress(stored)
  assert len(raw)==r['raw']['bytes']and hashlib.sha256(raw).hexdigest()==r['raw']['sha256']
  if r['name']=='results.xml':
   xml=ET.fromstring(raw);cases=xml.findall('.//testcase');assert len(cases)==29 and all(not c.findall('failure')and not c.findall('error')and not c.findall('skipped')for c in cases)
   v['results']=dict(raw=r['raw'],stored=r['reference'],tests=29,cases=[dict(classname=c.attrib['classname'],name=c.attrib['name'],status=c.attrib.get('status'),result=c.attrib.get('result'))for c in cases])
  else:v['runtime']=dict(raw=r['raw'],stored=r['reference'],value=json.loads(raw))
 out.append(v)
print(json.dumps(out))
'''.replace('PAYLOAD',repr(rows))
r=remote('NativeBuilder-A3-original-receipts-20261205','11',s,timeout=55)
(T/'tl-NativeBuilder-A3-original-receipts-20261205.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
for row in r:print(json.dumps(dict(host=row['host'],results=row['results'],runtime_keys=list(row['runtime']['value'])),ensure_ascii=False))
