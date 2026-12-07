from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import hashlib,json,sys,time
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Gen-Ns-one-to32-independent-analysis4-20261130';sys.path.insert(0,str(B/'operators/generated-catalogue-capture-20261130'));from Scripts.StructTrain.TimeLearner.runtime import file_record;from Scripts.StructTrain.TimeLearner.external_archive import resolve
arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');p=arc/'experiments/2026-11-30/Gen-Ns1-to32-independent-analysis4-20261130.json';old_failure=json.loads((O/'failure.json').read_bytes());assert old_failure['reason'].startswith('file changed during provenance capture:');receipt=json.loads(p.read_bytes());resolve(receipt['primary'],arc);resolve(receipt['bundle'],arc);r=json.loads((O/'result.json').read_bytes());assert len(r['cases'])==2 and all(len(x['cases'])==6 for x in r['cases'])and len(r['refusals'])==2;cache=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Gen-Ns-one-to32-independent-analysis4-20261130');assert json.loads((cache/'result.json').read_bytes())==r and len(list((cache/'figures').glob('*.png')))==14;previous=None
for i in range(6):
 try:
  now=file_record(p)
  if previous==now:break
  previous=now
 except(OSError,RuntimeError):previous=None
 time.sleep(2)
else:raise RuntimeError('owned_catalogue_metadata_not_settled')
v=dict(execution='completed',native_probe_audits=12,Native_refusals=2,cache=str(cache),catalogue=now,receipt=receipt,original_failure_retained=True,recovery_scope='Publication metadata only; no Native or analysis rerun',new_native_model_calls=0);target=O/'publication-recovery-terminal.json'
with target.open('x')as f:json.dump(v,f,indent=2)
print(json.dumps(dict(recovered_terminal=file_record(target),catalogue=now,cache=str(cache),native_probe_audits=12,Native_refusals=2,new_native_model_calls=0)))
'''
print(remote('Ns-one-to32-publication-recovery','4',s,timeout=60))
