from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys,subprocess
B=Path('/home/user/Nmsdk-experiments');source='classic-ns-balanced-short16-worker4-20261202-r2';C=B/'requests'/source;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner import closed_primary_bundle,external_archive
refs=[];repos=[]
for p in [C,Path(q['design_gate_request']['path']).parent]:
 repos.append({'path':str(p),'commit':subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()})
for p in [B/'readbacks'/Path(q['design_gate_request']['path']).parent.name/'terminal.json']:
 if p.is_file():refs.append(file_record(p))
print(json.dumps({'control_repositories':repos,'auxiliary_records':[q['runtime'],q['source_manifest'],*refs],'archive_marker':file_record(Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive/archive.root.json')),'actor_apis':{'closed_bundle':str(closed_primary_bundle.__file__),'store_data2':hasattr(external_archive,'store_data2')}}))
'''
r=remote('ClassicNs-short16-Git-controls-and-archive-roles-20261203','4',s,timeout=45);(T/'tl-ClassicNs-short16-Git-controls-and-archive-roles-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
