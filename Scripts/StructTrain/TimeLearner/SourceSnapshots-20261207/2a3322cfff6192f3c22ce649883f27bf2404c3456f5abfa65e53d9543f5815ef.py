from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,xml.etree.ElementTree as ET
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-physical-before-history-native10-20261202-r4/snapshot/native-gate');out={}
for name in ['result.json','process/result.json']:
 p=O/name
 if p.exists():
  q=json.loads(p.read_bytes());out[name]={k:v for k,v in q.items()if k not in ('runtime','source','observations','artifacts','traceback','loaded_files','source_closure')}
p=O/'native.xml'
if p.exists():
 root=ET.parse(p).getroot();out['JUnit']=[dict(id=c.get('classname')+'.'+c.get('name'),failures=[(f.get('message')or f.text or'')[:1800]for f in c.findall('failure')+c.findall('error')],status=c.get('status'),result=c.get('result'))for c in root.iter('testcase')]
for name in ['stdout.log','stderr.log','process/stdout.log','process/stderr.log']:
 p=O/name
 if p.exists():out[name]=p.read_bytes()[-2000:].decode(errors='replace')
print(json.dumps(out))
'''
r=remote('physical-snapshot-r4-actual-test-diagnostics','12',s,timeout=45);(T/'tl-physical-snapshot-r4-actual-test-diagnostics-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
