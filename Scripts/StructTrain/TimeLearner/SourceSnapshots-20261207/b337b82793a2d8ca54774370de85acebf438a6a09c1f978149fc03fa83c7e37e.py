from pathlib import Path
import json,base64,hashlib
b=Path('C:/Projects/TimeLearnerWorker');c=b/'artifact-controls/original-Branch-g2-full-primary-df8';terminal=json.loads((c/'supervisor-terminal.json').read_bytes())
assert terminal['execution']=='completed'and terminal['all_processes_closed']and terminal['archive']['sha256']=='4f0dfa246c62e0dc9e76a4d835cd20cb019936019dc23ffc365ac4e72c8737bc'
files={'bundle.json':Path(terminal['bundle']['path'])}
for name in ['controls.bundle','request.json','source-inventory.json','process-result.json','supervisor-terminal.json','archive-runtime.json','original-state-envelope-scalars.json','dispatch.json']:files[name]=c/name
result={}
for name,p in files.items():
 raw=p.read_bytes();assert 0<len(raw)<2*1024**2
 result[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'data_base64':base64.b64encode(raw).decode('ascii')}
old=b/'jobs/windows-branch-count-two-sweeps-g2'
for name,rel in [('original-cli.json','cli.json'),('original-train-runtime.json','train/process/runtime.json')]:
 p=old/rel
 if p.is_file()and p.stat().st_size<2*1024**2:
  raw=p.read_bytes();result[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'data_base64':base64.b64encode(raw).decode('ascii')}
print(json.dumps({'kind':'timelearner_closed_archive_descriptor_transfer','schema_version':1,'files':result,'archive_sha256':terminal['archive']['sha256'],'archive_bytes':terminal['archive']['size']}))
