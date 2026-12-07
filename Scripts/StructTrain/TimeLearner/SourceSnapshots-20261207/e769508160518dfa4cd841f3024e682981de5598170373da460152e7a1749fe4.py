import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,sys,csv,math
from pathlib import Path
sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
P=Path('/home/user/TimeLearnerCadenceOutputs');old=P/'M40-legacy-growth-routing-original-reproduction-20261204-r2/regression/native/legacy-growth-routing';new=P/'M40-legacy-growth-routing-corrected-acceptance-20261204-r1/regression/native/legacy-growth-routing';out={}
for mode in ['Ns','Rs']:
 pairs=[]
 for i in range(5):
  a=json.loads((old/mode/('routing-'+str(i)+'.json')).read_bytes());b=json.loads((new/mode/('routing-'+str(i)+'.json')).read_bytes());am=a['identity']['model'];bm=b['identity']['model']
  assert a['identity']['sha256']==canonical_model_sha256(am) and b['identity']['sha256']==canonical_model_sha256(bm)
  assert set(am)==set(bm)
  other={k for k in am if k!='bindings'and am[k]!=bm[k]}
  left={json.dumps(v,sort_keys=True,separators=(',',':'))for v in am['bindings']};right={json.dumps(v,sort_keys=True,separators=(',',':'))for v in bm['bindings']};removed=[json.loads(v)for v in sorted(left-right)];added=[json.loads(v)for v in sorted(right-left)]
  assert not other and not added
  if i<4:assert not removed
  else:assert removed==[dict(kind='stimulus_port',slot='0',source='burst',target='$.Dendrite1_9.ExcSynapse1:Input')]
  pairs.append(dict(model_time=a['model_time'],old_revision=a['identity']['sha256'],corrected_revision=b['identity']['sha256'],removed=removed,added=added,all_other_model_fields_equal=True))
 oldlines=(old/mode/'trace.csv').read_bytes().splitlines();newlines=(new/mode/'trace.csv').read_bytes().splitlines();assert newlines[:len(oldlines)]==oldlines
 rows=positive=0;last=0.;last_source=0.;onsets=[]
 with(new/mode/'trace.csv').open(newline='')as f:
  for record in csv.DictReader(f):
   v={k:float(n)for k,n in record.items()};assert all(math.isfinite(x)for x in v.values());assert v['listener_input']==v['source_output'] and v['foreign_output']==0.
   if v['source_output']>0.:
    positive+=1
    if last_source<=0.:onsets.append(v['model_time'])
   last=v['model_time'];last_source=v['source_output'];rows+=1
 result=json.loads((new/mode/'result.json').read_bytes());assert result['two_tip_moves_observed']and result['external_listener_preserved']and result['foreign_input_preserved'];assert last>=9.704 and any(t>8.704 for t in onsets)
 out[mode]=dict(graph_comparisons=pairs,old_trace_prefix_equal_bytes=True,old_prefix_samples=len(oldlines)-1,corrected_trace=file_record(new/mode/'trace.csv'),corrected_samples=rows,corrected_last_model_time=last,positive_stimulus_samples=positive,stimulus_onsets_after_second_move=[t for t in onsets if t>8.704],all_corrected_samples_finite=True,listener_equal_in_all_samples=True,foreign_zero_in_all_samples=True,result=file_record(new/mode/'result.json'))
print(json.dumps(dict(kind='timelearner_original_corrected_routing_semantic_AB_readback',schema_version=1,cases=out,new_Native_calls=0,all_parameters_child_order_and_caches_equal=True,only_removed_binding='burst -> $.Dendrite1_9.ExcSynapse1:Input',primary_archive_published=False,scientific_verdict=None)))
'''
r=remote('corrected-routing-semantic-AB-reader-20261204','17',s,timeout=55);(T/'tl-corrected-routing-semantic-AB-reader-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
print(json.dumps(dict(parameters_and_caches_equal=r['all_parameters_child_order_and_caches_equal'],cases={k:dict(prefix_equal=v['old_trace_prefix_equal_bytes'],old_samples=v['old_prefix_samples'],corrected_samples=v['corrected_samples'],last_time=v['corrected_last_model_time'],later_stimulus=v['stimulus_onsets_after_second_move'])for k,v in r['cases'].items()})))
