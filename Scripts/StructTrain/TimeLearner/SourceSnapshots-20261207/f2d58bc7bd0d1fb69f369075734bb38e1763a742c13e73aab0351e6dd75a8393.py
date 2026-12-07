from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/profile-science-7940aa3bbc24-exact-20261204')
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
O=Path('/home/user/Nmsdk-experiments/readbacks/Worker4-CNs-On-original-pair-independent-20261205-r3');A=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');rows=[];metadata={}
for host,topology in [('12','Classic'),('17','Branch')]:
 if not(O/('LT-report-'+host+'.json')).is_file():
  print(json.dumps(dict(completed=False,missing_host=host)));raise SystemExit(0)
 root=Path('/home/user/Nmsdk-experiments/readbacks/Worker4-CNs-On-original-pair-independent-20261205-r1/restored-12')if host=='12'else O/'restored-17'
 N=root/'source-20/frozen-test/native';spec,obs=load_physical_model_data_evaluation(N/'evaluation.json')
 fm=json.loads((O/('figure-manifest-'+host+'.json')).read_bytes());lt=json.loads((O/('LT-report-'+host+'.json')).read_bytes());audit=json.loads((O/(host+'-frozen-test-audit.json')).read_bytes());bound={v['trial_id']:v for v in obs}
 assert len(bound)==8 and set(bound)=={v['trial_id']for v in fm['figures']}=={v['trial_id']for v in lt['trials']}
 assert lt['source_model_revision']==spec['model_revision']==audit['metrics']['model_revision']and lt['threshold']==audit['metrics']['effective_threshold']
 classified={r['trial_id']:r['classification']for r in audit['metrics']['trials']};trial_rows=[]
 for f in fm['figures']:
  v=bound[f['trial_id']];t=next(t for t in lt['trials']if t['trial_id']==f['trial_id'])
  assert f['sample_id']==v['sample_id']==t['sample_id']and f['model_revision']==v['model_before']==v['model_after']==spec['model_revision']
  assert f['actual_reset_policy']==v['reset_policy']and f['frequency_hz']==v['frequency_hz']and f['onset']==v['stimulus_onset']
  assert f['relative_stimulus_times']==v['relative_stimulus_times']and f['relative_spike_times']==v['relative_spike_times']and t['actual_spike_times']==v['spike_times']
  assert f['response']==classified[v['trial_id']]and t['source_descriptor']==v['threshold_potential_source']and t['observation_complete']==v['complete']and t['observation_valid']==v['valid']
  assert f['recorded_soma_maximum_times']==[max(v['samples'],key=lambda sample:sample['soma'][i])['time']-v['stimulus_onset']for i in range(f['soma_count'])]
  m=t['recorded_global_maximum'];index=m['sample_index'];assert 0<=index<len(v['samples'])and m['value']==max(x['lt_potential']for x in v['samples'])==v['samples'][index]['lt_potential']and m['time']==v['samples'][index]['time']
  assert any(x['view']=='overview'and x['begin']==v['begin']and x['end']==v['end']for x in t['views'])and all(x['reference_level']==lt['threshold']for x in t['views'])
  trial_rows.append(dict(trial_id=v['trial_id'],sample_id=v['sample_id'],response=f['response'],actual_input_times=v['stimulus_times'],actual_spike_times=v['spike_times'],LT_peak=m,Soma_components=f['soma_count']))
 rows.append(dict(host=host,topology=topology,observations=8,model_revision=spec['model_revision'],threshold=lt['threshold'],all_Soma_and_LT_figure_bindings_match_actual_source=True,trials=trial_rows))
 metadata[host]={n:json.loads((O/n).read_bytes())for n in('figure-manifest-'+host+'.json','LT-report-'+host+'.json','cases-so-far-'+host+'.json')}
print(json.dumps(dict(completed=True,rows=rows,metadata=metadata,new_Native_calls=0)))
'''
q=remote('CNs-all16-Test-figure-semantic-bindings-20261205','4',s,timeout=55)
(T/'tl-CNs-all16-Test-figure-semantic-bindings-20261205.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),'utf8')
if q.get('completed'):
 for host,v in q['metadata'].items():
  (T/('tl-CNs-'+('Classic'if host=='12'else'Branch')+'-figure-metadata-20261205.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(dict(completed=q['completed'],rows=[dict(topology=r['topology'],observations=r['observations'],all_bindings_match=r['all_Soma_and_LT_figure_bindings_match_actual_source'])for r in q.get('rows',[])],missing_host=q.get('missing_host'))))
