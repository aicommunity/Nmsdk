from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,hashlib,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');S=B/'readbacks/M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2'
v=json.loads((S/'result.json').read_bytes())if(S/'result.json').is_file()else {'cases':[]}
rows=[]
for case in v['cases']:
 rows.append({k:x for k,x in case.items()if k!='phases'})
C=B/'requests/M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2';q=json.loads((C/'request.json').read_bytes())
ac=Path(q['audit_controls']);aq=json.loads((ac/'request.json').read_bytes());source=Path(aq['source']);rows=[]
def shape(v,depth=0):
 if isinstance(v,dict):return {k:shape(x,depth+1)for k,x in v.items()}if depth<2 else dict(keys=list(v))
 if isinstance(v,list):return dict(length=len(v),first=shape(v[0],depth+1)if v else None)
 if isinstance(v,str)and len(v)>220:return v[:160]+' [truncated]'
 return v
for profile in ['asymrm_c1nf','tau_h0_cquarter']:
 N=source/profile/'train/native';p=N/'train_stopped_summary.json';raw=p.read_bytes();z=json.loads(raw);h=z['historical_summary'];cs=h['candidates'];plan=h['runtime_plan']
 scalar_keys=['actual_model_revision','model_epoch','outcome','reason','closed_boundary','transcript_model_epoch','certificate','restored_live_authority']
 keys=['input_index','measurement_purpose','model_revision','model_epoch','parameters','timing_low','timing_high','amplitude_residual','within_timing','within_amplitude','measurement_group_id']
 e=N/'execution.json';eraw=e.read_bytes();execution=json.loads(eraw)
 rows.append(dict(profile=profile,summary_file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),actual={k:z.get(k)for k in scalar_keys},actual_parameters=z['parameters'],historical={k:h.get(k)for k in ['actual_model_revision','model_epoch','outcome','reason','search_probes','applied_edits','reference_complete','final_group_ids','tolerances']},plan={k:plan[k]for k in ['maximum_model_seconds','maximum_wall_seconds','search']},candidates=[{k:c[k]for k in keys}for c in cs],rejections=h['rejections'],execution_file=dict(path=str(e),size=len(eraw),sha256=hashlib.sha256(eraw).hexdigest()),execution={k:execution[k]for k in ['execution','training_outcome','validity','job_sha256','sha256']if k in execution}))
audits=[];au=Path(q['audit_directory'])
for profile in ['asymrm_c1nf','tau_h0_cquarter']:
 p=au/(profile+'-Train-audit.json');raw=p.read_bytes();a=json.loads(raw)['training_audit'];sa=a['source_audit'];audits.append(dict(profile=profile,file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),stopped_audit={k:a[k]for k in ['package_digest_verified','training_outcome','model_revision','model_epoch','transcript_model_epoch','certificate_consistent','exact']},historical_audit={k:sa[k]for k in ['package_digest_verified','training_outcome','model_revision','mathematical_exact','logical_groups','native_probes','sampled_frames','native_execution_verified','terminal_provenance_verified']}))
terminal=au/'terminal.json';raw=terminal.read_bytes();z=json.loads(raw);pub=dict(file=dict(path=str(terminal),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),execution=z['execution'],catalogue=z['catalogue'])
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source=str(source),rows=rows,earlier_full_audits=audits,earlier_publication=pub,new_Native_calls=0,current_read_is_full_audit=False,original_execution_not_reattested=True)))
'''
v=remote('M40-Rs-training-stop-scope-20261201','17',s,timeout=60)
print(json.dumps(dict(UTC=v['UTC'],profiles=[dict(profile=r['profile'],outcome=r['actual']['outcome'],reason=r['actual']['reason'],final_groups=len(r['historical']['final_group_ids']),candidates=len(r['candidates']))for r in v['rows']],audits=v['earlier_full_audits'],publication=v['earlier_publication']),ensure_ascii=False))
