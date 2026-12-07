from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');J='Worker4-ClassicNs-AsymRm-Cpair-full-primary-audit-20261201';q=json.loads((B/'requests'/J/'request.json').read_bytes());c=json.loads(Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/'+J+'.json').read_bytes());out=dict(request={k:v for k,v in q.items()if k not in ['worker_sha256']},catalogue_keys=list(c),case_metadata=[])
for case in c.get('cases',[]):out['case_metadata'].append({k:v for k,v in case.items()if k not in ['audit','snapshot','files','profiles','inventory']})
O=B/'readbacks/Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201';out['original_files']=[p.relative_to(O).as_posix()for p in O.rglob('*')if p.is_file()and p.name in ['terminal.json','summary.json','train_stopped_summary.json','request.json','result.json']][:40]
print(json.dumps(out))
'''
v=remote('Worker4-Ns-training-limit-sources-20261201','4',s);print(json.dumps(v))
