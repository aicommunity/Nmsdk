from pathlib import Path
import os,sys,json,base64,hashlib
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
poll=json.loads((T/'tl-L8-primary-archive-poll.json').read_bytes())['terminal.json'];expected=poll['catalogue_object']['sha256']
s=r"""from pathlib import Path
import base64,hashlib,json
A=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');p=A/'experiments/2026-12-02/Win14-ConsoleLive-physical-first-write-gate-20261202.json';raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED;d=json.loads(raw);objects={}
for name,ref in d['objects'].items():
 p=A/ref['object'];assert p.resolve(strict=True).is_relative_to(A) and p.stat().st_size==ref['bytes']<=3*1024**2
 raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==ref['sha256'];objects[name]=base64.b64encode(raw).decode()
print(json.dumps(dict(catalogue=d,objects=objects)))
""".replace('EXPECTED',repr(expected))
r=remote('L8-primary-independent-fetch','17',s,timeout=90);base=T/'tl-independent-L8-primary-20261202';assert not base.exists();base.mkdir()
for name,encoded in r['objects'].items():
 raw=base64.b64decode(encoded,validate=True);ref=r['catalogue']['objects'][name];assert len(raw)==ref['bytes'] and hashlib.sha256(raw).hexdigest()==ref['sha256'];(base/name).write_bytes(raw)
restored=base/'restored';restoration=restore_native_bundle(base/'bundle.json',restored)
name='win14-physical-first-console-live-20261202-r4';O=restored/'jobs'/name;terminal=json.loads((O/'terminal.json').read_bytes());rows=[]
def local_original(path):
 marker='/jobs/';s=path.replace('\\','/');assert marker in s;return restored/'jobs'/s.split(marker,1)[1]
for row in terminal['cases']:
 source=local_original(row['snapshot']['path']);raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['snapshot']['sha256'] and len(raw)==row['snapshot']['size']
 model=json.loads(raw);a=audit_physical_model_data(model);assert a['model_revision']==row['model_revision'] and model['schema_version']==4 and model['certificate'] is None
 if not row['expected_write_refusal']:
  native=source.parent;job=json.loads((native/'job.json').read_bytes());audit_execution('train',native,job)
 else:
  assert not (source.parent/'execution.json').exists();process=json.loads((O/(row['id']+'-process.json')).read_bytes());assert process['execution']=='process_error' and process['returncode']==2 and process['all_processes_closed']
 eval_term=local_original(row['evaluation_terminal']['path']);native=eval_term.parent/'native';job=json.loads((native/'job.json').read_bytes());result=audit_execution('physical-model-evaluate',native,job,(job['source_model_data'],));counts=result['metrics']['pooled_counts']
 assert result['frozen_model_verified'] and counts==row['counts'] and len(result['metrics']['trials'])==8
 rows.append(dict(id=row['id'],model_revision=a['model_revision'],original_source_execution=row['source_execution'],complete_frozen_observations=8,counts=counts,physical_snapshot_audited=True,training_authority_inferred=False))
assert len(rows)==4 and terminal['expected_write_refusals']==2 and terminal['complete_frozen_observations']==32
out=dict(kind='timelearner_independent_console_live_physical_first_reader',schema_version=1,catalogue_sha256=expected,inventory_verified=True,restoration=restoration,cases=rows,new_native_calls=0,new_Train=False,compiled_runtime_readmitted=False,source_execution_reclassified=False,whole_L8_closed=False,scientific_verdict=None)
(T/'tl-independent-L8-primary-20261202-result.json').write_text(json.dumps(out,indent=2,default=str)+'\n','utf8');print(json.dumps({k:v for k,v in out.items() if k!='restoration'}))
