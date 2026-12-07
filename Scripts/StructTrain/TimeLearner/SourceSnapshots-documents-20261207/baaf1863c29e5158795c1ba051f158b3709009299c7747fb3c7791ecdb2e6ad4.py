from pathlib import Path
import json,sys,math
sys.dont_write_bytecode=True
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-Branch32-scientific-fj10');p=json.loads((out/'restored/projection.json').read_bytes());rows=[];all_diffs=[]
for b in p['source_bindings']:
 o=json.loads((out/'restored'/b['path']).read_bytes());samples=o['samples'];assert all(type(s['soma'][0])in [int,float]and math.isfinite(s['soma'][0])and type(s['lt_potential'])in[int,float]and math.isfinite(s['lt_potential'])for s in samples);diff=max(abs(s['soma'][0]-s['lt_potential'])for s in samples);all_diffs.append(diff)
 if o['label']!='target':continue
 vals=[s['soma'][0]for s in samples];max_value=max(vals);peak=samples[vals.index(max_value)];rows.append(dict(case=b['case'],target_position=b['index'],observation=b,first_recorded_potential=vals[0],maximum_potential=max_value,maximum_absolute_time=peak['time'],maximum_time_from_first_input=peak['time']-o['stimulus_times'][0],maximum_time_from_last_input=peak['time']-o['stimulus_times'][-1],actual_stimulus_times=o['stimulus_times'],actual_spike_times=o['spike_times'],spike_times_from_first_input=[t-o['stimulus_times'][0]for t in o['spike_times']],spike_times_from_last_input=[t-o['stimulus_times'][-1]for t in o['spike_times']],samples=len(samples),all_soma_and_LT_recordings_equal=diff==0))
assert len(rows)==32;result=dict(kind='timelearner_Branch32_recorded_target_extrema',schema_version=1,source_primary_catalog=p['original_primary_catalog'],source_primary=p['original_primary'],cases=rows,observations_checked=256,maximum_soma_LT_recording_difference=max(all_diffs),maximum_is_first_occurrence_in_complete_recorded_window=True,new_classification_rule=False,original_classifications_changed=False,new_simulation_performed=False,scientific_verdict=None);f=out/'recorded-target-extrema-fj14.json';assert not f.exists();f.write_text(json.dumps(result,indent=2)+'\n');groups={}
for row in rows:
 key=row['case'].split('-',1)[1];g=groups.setdefault(key,dict(cases=0,first_maximum_ms=[],maximum_potentials=[],initial_potentials=[],target_spike_counts=[]));g['cases']+=1;g['first_maximum_ms'].append(round(row['maximum_time_from_first_input']*1000,6));g['maximum_potentials'].append(row['maximum_potential']);g['initial_potentials'].append(row['first_recorded_potential']);g['target_spike_counts'].append(len(row['actual_spike_times']))
for g in groups.values():
 g['first_maximum_ms']=sorted(set(g['first_maximum_ms']))
for key,g in groups.items():
 values=g.pop('maximum_potentials');initial=g.pop('initial_potentials');g.update(maximum_potential_range=[min(values),max(values)],initial_potential_range=[min(initial),max(initial)])
print(json.dumps({'groups':groups,'maximum_soma_LT_recording_difference':max(all_diffs),'selected_r3':[r for r in rows if r['case']in ['r3-short-reset','r3-short-preserve']]}))
