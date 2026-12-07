from pathlib import Path
import os,sys,json,base64,hashlib,xml.etree.ElementTree as ET,unittest,contextlib
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
s=r"""from pathlib import Path
import json,base64,hashlib
A=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');assert (A/'archive.root.json').is_file();results={}
for host,expected in [('14','cf4e6ecc5d76fcc1d993344322ca2ed1bc2c0538395bb90349f46ea2f8c7ba0b'),('8','ea542019c8ce4d1256cc3be06c2e9887f5c993714ae8dbe837d47e842d5181d8')]:
 p=A/'experiments/2026-12-02'/('Win'+host+'-closed-native-acceptance-primary-20261202.json');raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==expected;catalogue=json.loads(raw);objects={}
 for name,ref in catalogue['objects'].items():
  p=A/ref['object'];assert p.resolve(strict=True).is_relative_to(A) and p.stat().st_size==ref['bytes']<=2*1024**2
  raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==ref['sha256'];objects[name]=base64.b64encode(raw).decode()
 results[host]=dict(catalogue=catalogue,objects=objects,catalogue_sha256=expected)
print(json.dumps(results))
"""
r=remote('independent-closed-native-primary-read','17',s,timeout=90)
base=T/'tl-independent-closed-native-primary-20261202';assert not base.exists();base.mkdir();out={}
for host,value in r.items():
 local=base/host;local.mkdir()
 for name,encoded in value['objects'].items():
  raw=base64.b64decode(encoded,validate=True);ref=value['catalogue']['objects'][name];assert len(raw)==ref['bytes'] and hashlib.sha256(raw).hexdigest()==ref['sha256'];(local/name).write_bytes(raw)
 restored=local/'restored';restoration=restore_native_bundle(local/'bundle.json',restored)
 junit=list((restored/'native-job/native-gate').glob('**/native-tests.xml'))
 if not junit:junit=[p for p in (restored/'native-job').rglob('*.xml') if ET.parse(p).getroot().tag in ('testsuites','testsuite')]
 assert len(junit)==1,[str(p) for p in junit]
 cases=list(ET.parse(junit[0]).iter('testcase'));assert len(cases)==(18 if host=='14' else 15)
 assert all(not c.findall('failure') and not c.findall('error') and not c.findall('skipped') and c.get('status')!='notrun' for c in cases)
 out[host]=dict(catalogue_sha256=value['catalogue_sha256'],objects=value['catalogue']['objects'],restored_file_inventory_verified=True,restoration=restoration,junit_tests=len(cases),failures=0,skips=0,new_native_calls=0)
 if host=='14':
  files=list((restored/'native-job').rglob('classic-native-physical-data.json'));print('DATA4_TOPLEVEL',sorted(p.name for p in (restored/'native-job/native-gate').iterdir()))
  data_dirs=[p.parent for p in (restored/'native-job').rglob('classic-closed-physical-data.json')]
  # The corpus directory is specified by the original retained gate declaration.
  for p in (restored/'native-job').rglob('*.json'):
   if 'physical' in p.name.lower() and p.stat().st_size<12000: print('CORPUS_CANDIDATE',str(p.relative_to(restored)))
(T/'tl-independent-closed-native-primary-20261202-result.json').write_text(json.dumps(out,indent=2,default=str)+'\n','utf8')
print(json.dumps({h:{k:v for k,v in x.items() if k not in ('restoration','objects')} for h,x in out.items()}))
