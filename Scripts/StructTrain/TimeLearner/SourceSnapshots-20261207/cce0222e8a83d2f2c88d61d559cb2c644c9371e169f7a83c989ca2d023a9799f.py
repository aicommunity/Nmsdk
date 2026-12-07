from pathlib import Path
import os,json
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
env=json.loads((T/'tl-cycle-M40-effective-domain-read-current-20261201-20261130.json').read_bytes());assert env['rc']==0;v=json.loads(env['stdout'])
terminal=v['files']['terminal.json']['value'];assert terminal['execution']=='completed'and terminal['domains']==terminal['verified_domains']==21
diagnostic=v['files']['domain-diagnostic.json']['value'];assert diagnostic['source_training_outcome']=='budget_exhausted'and diagnostic['source_reason']=='maximum_sweeps_exhausted'
assert len(diagnostic['selected_local_restores'])==3 and all(c['at_effective_minimum']is True and c['at_declared_minimum']is False for c in diagnostic['selected_local_restores'])
old=json.loads((D/'ClassicRsSearchLimits-20261201.json').read_bytes())
out=dict(kind='timelearner_Classic_Rs_effective_domain_verified_read',schema_version=1,UTC=v['UTC'],readback=v,dispatch=json.loads(json.loads((T/'tl-cycle-M40-ClassicRs-quarter-effective-domain-read-20261201-dispatch-20261130.json').read_bytes())['stdout']),request=json.loads((T/'M40-ClassicRs-quarter-effective-domain-read-20261201-controls/request.json').read_bytes()),earlier_full_primary_publication=old['source_read']['earlier_publication'],code_review_pulse_commit='0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8',fresh_final_certificate=False,full_training_reaudit=False,new_Native_calls=0,source_bytes_unchanged=True,scientific_verdict=None)
p=D/'ClassicRsEffectiveDomain-20261201.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n','utf-8')
print(json.dumps(dict(verified_domains=21,selected_at_effective_floor=3,first_policy=diagnostic['domains'][0]['policy'],first_native_interval={k:diagnostic['domains'][0]['audit'][k]for k in ['minimum_resistance','maximum_resistance']},unchanged_outcome=diagnostic['source_training_outcome']),ensure_ascii=False))
