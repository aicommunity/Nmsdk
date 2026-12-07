from pathlib import Path
import os,sys,json,datetime
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):(R/n).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
a=load(R/'StructuralInhibitionScientificProgress-20261203.json');cases=a['scientific_cases'];changed=[];now=datetime.datetime.now(datetime.timezone.utc).isoformat()
for ip,case,job in [('12','Classic-Ns-Gen-next_segment','Jump12-inhibition-ClassicNs-NextSeg-retained-recognition-20261203-r1'),('12','Classic-Ns-Gen-segment_ei','Jump12-inhibition-ClassicNs-SegEI-retained-recognition-20261203-r1'),('12','Classic-Ns-Preinh2_5-both','Jump12-inhibition-ClassicNs-Preinh-retained-recognition-20261203-r1'),('12','Classic-Rs-Gen-off','Jump12-inhibition-ClassicRs-Off-retained-recognition-20261203-r1'),('17','Branch-Ns-Gen-off','M40-inhibition-BranchNs-Off-retained-recognition-20261203-r3'),('12','Branch-Rs-Gen-off','Jump12-inhibition-BranchRs-Off-retained-recognition-20261203-r1')]:
 state=load(T/('tl-finite20-current-'+ip+'-20261203.json')).get(job,{})
 if 'terminal.json'not in state:continue
 t=state['terminal.json'];test=t['Test'];c=test['counts'];assert t['execution']=='completed'and t['all_owned_Native_groups_closed']and'MainPID=0\n'in state['unit'];assert test['complete_observations']==8 and test['frozen_model_verified']and c['TP']+c['FN']==1 and c['FP']+c['TN']==7 and t['source_training_outcome']==cases[case]['training_outcome'];assert t['proposal']['status']!='candidate'or(t['confirmation']['complete_observations']==8 and t['confirmation']['frozen_model_verified'])
 s=r'''from pathlib import Path
import json,hashlib
N=Path(NATIVE);out=[]
for p in sorted(N.glob('trial-*.json')):
 v=json.loads(p.read_bytes())
 if v.get('label')=='target':
  raw=p.read_bytes();out.append(dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),trial={k:x for k,x in v.items()if k!='samples'}))
print(json.dumps(dict(trial_files=len(list(N.glob('trial-*.json'))),targets=out)))
'''.replace('NATIVE',repr(('/home/user/Nmsdk-experiments'if ip=='12'else'/media/user/Data/TimeLearnerRefactor')+'/readbacks/'+job+'/frozen-test/native'))
 timing=remote(job+'-actual-target-timing',ip,s);assert timing['trial_files']==8 and len(timing['targets'])==1;target=timing['targets'][0];trial=target['trial'];assert trial['complete']and trial['valid']and not trial['censored']and trial['model_before']==trial['model_after']==test['model_revision']and trial['spike_count']==len(trial['relative_spike_times']);early=sum(v<trial['relative_stimulus_times'][-1]-1e-9 for v in trial['relative_spike_times']);d=load(T/(job+'-dispatch.json'));name='Retained-'+case+'-ActualResult-20261203.json'
 cases[case].update(recognition='completed actual native import/baseline8/confirmation-if-candidate/separate frozenTest8',recognition_job_id=job,recognition_controls_commit=d['control_commit'],recognition_request_sha256=d['request_sha256'],calibration=t['proposal']['status'],Test_counts=c,effective_Test_threshold=test['effective_threshold'],recognition_model_revision=test['model_revision'],model_unchanged_in_frozen_Test=True,recognition_publication='pending full external primary',figures='pending independent primary reader and figures',target_relative_spike_times=trial['relative_spike_times'],last_relative_stimulus_time=trial['relative_stimulus_times'][-1],early_target_spike_count=early,actual_target_observation=target['file'],actual_result_receipt=name)
 write(name,dict(kind='timelearner_actual_retained_Linux_recognition_result',schema_version=1,UTC=now,case_id=case,control=d,actual_closed_readback=state,actual_target_timing=timing,early_target_spike_count=early,source_status_unchanged=True,new_Train=False,primary_publication_complete=False,independent_reader_complete=False,figures_complete=False,whole_plan_complete=False,scientific_verdict=None));changed.append(dict(case=case,counts=c,target_relative_spike_times=trial['relative_spike_times'],early_target_spikes=early))
done=[k for k,v in cases.items()if'Test_counts'in v];a.update(UTC=now,completed_current_model_recognition_cases=done,current_verified_results_summary=str(len(done))+' models have actual complete frozen Test; all20 Native Trains closed. Original non-convergence and early target events retained; full external primary/independent readers remain separate.');write('StructuralInhibitionScientificProgress-20261203.json',a)
b=load(R/'InhibitionFrozenRecognitionResults-20261203.json');b.update(UTC=now,cases={k:cases[k]for k in done},completed_models=len(done));write('InhibitionFrozenRecognitionResults-20261203.json',b)
print(json.dumps(dict(completed_Test_models=len(done),new_results=changed,remaining_Test_case_ids=[k for k in cases if k not in done])))
