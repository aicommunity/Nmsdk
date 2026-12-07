from pathlib import Path
import datetime,hashlib,json,os,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
fleet=json.loads((T/'tl-fleet-further-parallel-20261201-a1.json').read_bytes())
fresh=json.loads((T/'tl-parallel-fresh-capacity-20261202-c1.json').read_bytes())
retry=json.loads((T/'tl-parallel-fresh-win8-retry-20261202-c2.json').read_bytes())
m40=next(r['observation']for r in fresh['workers']if r['name']=='M40')
closed=m40['closed_short16'];groups=[g for c in closed['cases']for g in c['groups']]
assert len(closed['cases'])==16 and len(groups)==32
assert all(g['execution']=='completed'and g['all_processes_closed']for g in groups)
assert not any(g['persisted_peak_fields']or g['state_peak_fields']for g in groups)
def card(name):
 p=T/name;b=p.read_bytes();return dict(name=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
rows=[]
for name,first,later,condition in [
 ('Elder',2,3,'next frozen cohort; large output on verified disk2tb; existing Train unchanged'),
 ('M40',4,5,'four admitted; five require a separately verified smaller complete memory profile within existing 32-GiB Main and the physical-core limit'),
 ('Win14',4,4,'next frozen cohort with schema2; current free RAM does not admit seven 2.5-GiB child trees'),
 ('Win8',6,6,'next frozen cohort with schema2; seven require at least 22.5 GiB available RAM; current UNC not admitted from SSH'),
 ('Jump12',7,7,'next ready independent cohort within existing 16-GiB Main; retain 32-GiB disk floor'),
 ('Worker4',2,2,'next cohort subject to unrelated CPU load and closure of previous job')]:
 f=next(w for w in fleet['workers']if w['name']==name);assert f['access']=='ok'
 rows.append(dict(worker=name,current_native_count=f['native_processes'],available_memory_bytes=f['observation']['memory']['available_bytes'],next_cohort_target=first,conditional_further_target=later,conditions=condition,these_targets_are_not_new_admissions=True))
doc=dict(kind='timelearner_parallel_growth_after_closed16_readback',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),
 read_only=True,new_Native_calls=0,running_requests_changed=False,scientific_result=False,
 source_files=[card(n)for n in ['tl-fleet-further-parallel-20261201-a1.json','tl-parallel-fresh-capacity-20261202-c1.json','tl-parallel-fresh-win8-retry-20261202-c2.json']],
 observations=dict(fleet=fleet,resource_sample=fresh,Win8_local_retry=retry),
 closed_short16_summary=dict(cases=16,closed_groups=32,logical_output_bytes=closed['output']['logical_bytes'],final_complete_group_peaks_available=False,reason='No peak persisted in the 32 terminal-unit-state documents; a later low live RSS cannot reconstruct a complete final peak.'),
 next_cohorts=rows,total_next_target=sum(r['next_cohort_target']for r in rows),total_conditional_further_target=sum(r['conditional_further_target']for r in rows),
 interpretation=dict(disk_capacity_and_bandwidth_are_separate=True,no_sustained_disk_saturation_established_in_this_interval=True,export_and_simultaneous_SMB_publication_not_covered=True,training_peak_not_inferred_from_frozen_Test=True,conditional_M40_profile_not_accepted=True,additional_servers_required_for_these_targets=False))
out=R/'Docs/StructTrain/TimeLearner/ParallelGrowthClosed16-20261202.json'
out.write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps(dict(output=str(out),bytes=out.stat().st_size,closed_groups=len(groups),targets=[doc['total_next_target'],doc['total_conditional_further_target']],new_Native_calls=0)))
