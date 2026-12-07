from pathlib import Path
import os,sys,json,datetime,hashlib
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
T=Path(os.environ['TEMP']);D=R/'Docs/StructTrain/TimeLearner'
drift=json.loads((T/'tl-current-property-drift-20261201.json').read_bytes())
inherited=json.loads((T/'tl-current-inherited-source-review-20261201.json').read_bytes())
assert len(drift['after']['properties'])==217 and len(inherited['current']['shared_records'])==9
assert [(v['component'],v['name'],v['changed_source_fields'])for v in drift['records']if v['changed_source_fields']]==[('NNeuronTimeLearner','Delay',['setter_source_sha256']),('NNeuronTimeLearnerBranch','Delay',['setter_source_sha256'])]
assert set(inherited['changed_consumer_diffs'])=={'Calculate','Default','Reset'}
doc=dict(kind='timelearner_declared_and_inherited_source_refresh',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),declared_drift=drift,
 inherited_source_review=inherited,own_declared_property_count=217,inherited_shared_property_count=9,
 inherited_applies_to_both_learner_classes=True,source_only=True,runtime_acceptance=False,
 runtime_property_matrix_complete=False,semantic_equivalence_attested=False,scientific_verdict=None)
print(json.dumps(write_json_record(D/'PropertySourceRefresh-20261201.json',doc,output_root=D)['file']))
workers=[]
for name in ['M40','Jump12']:
 p=T/f'tl-cycle-{name}-cadence-timing-20261201-20261130.json';q=json.loads(p.read_bytes());assert q['rc']==0,q
 v=json.loads(q['stdout']);assert v['new_Native_calls']==0 and not v['all32_complete']
 workers.append(dict(worker=name,result=v))
proof=dict(kind='timelearner_partial_Rs_cadence_actual_timing',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=workers,
 full_mode_matrix_accepted=False,whole32_per_model_accepted=False,scientific_verdict=None,
 postprocessing_attempt=dict(previous_destination='RsCadencePartialTiming-20261201.json',
  error='FileExistsError: immutable existing evidence was not overwritten',
  recovery='Reuse the successfully returned read-only summaries under a new dated snapshot name; no Native calls repeated'))
print(json.dumps(write_json_record(D/'RsCadencePartialTiming-20261201-snapshot2.json',proof,output_root=D)['file']))
