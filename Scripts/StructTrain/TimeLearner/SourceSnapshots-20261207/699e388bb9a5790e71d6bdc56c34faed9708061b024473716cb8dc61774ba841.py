from pathlib import Path
import hashlib,json,os,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']).resolve();P=R/'Docs/StructTrain/TimeLearner/FurtherParallelism-20261202.json'
v=json.loads(P.read_bytes());key='follow_up_20261202_1221UTC';assert key not in v
fleet=json.loads((T/'tl-fleet-further-parallel-20261201-a1.json').read_bytes())
measure=json.loads((T/'tl-parallel-resource-refresh-20261202.json').read_bytes())
active=json.loads((T/'tl-parallel-active-fresh-20261202.json').read_bytes())
assert len(fleet['workers'])==len(measure)==6 and all(r['access']=='ok'for r in measure)
assert {r['name']for r in measure}=={w['name']for w in fleet['workers']}
for r in measure:
 o=r['observation'];assert o['sample_seconds']>=12 and not o['output_after'].get('truncated',False) and not o['output_after'].get('errors',[])
workers=[]
for w in fleet['workers']:
 o=w['observation'];workers.append(dict(name=w['name'],address=w['address'],UTC=o['UTC'],activity=w['activity'],native_processes=w['native_processes'],build_processes=w['build_processes'],cpu=o['cpu'],memory=o['memory']))
def card(p):
 raw=p.read_bytes();return dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
v[key]=dict(UTC='2026-12-02T12:22:00Z',source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),read_only=True,new_Native_calls=0,existing_jobs_reconfigured=False,scientific_verdict=None,fleet=workers,measurements=measure,active_readback=active,observer_sources=[card(T/n)for n in ['tl-further-parallel-fleet-20261201.py','tl-parallel-resource-refresh-20261202.py','tl-parallel-increase-disk-probe-20261202.py','tl-parallel-active-fresh-20261202.py']],next_frozen_cohort_targets=dict(Elder=2,M40=4,Win14=4,Win8=6,Jump12=7,Worker4=2),targets_are_current_admissions=False,targets_are_additional_to_existing_jobs=False,model_specific_gate_required=True,current_Jump12_geometry8_limits=dict(Python_bytes=2*1024**3,Native_bytes=8*1024**3),known_registry_capacity_bytes=dict(M40=32*1024**3,Jump12=16*1024**3),capacity_not_modified=True,train_and_export_memory_evidence='TrainingExportMemoryFailures-20261129.ru.md',interpretation=['Disk capacity and sustained IO throughput are separate limits.','Retained output depends on the complete case list, not only simultaneous processes.','A small working set does not establish a small committed-memory or export peak.','The snapshot does not measure simultaneous mass exports or SMB publication.','25 is a conditional placement target for suitable future cohorts, not an accepted or currently running count.'])
P.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
assert json.loads(P.read_bytes())[key]['new_Native_calls']==0
print('saved six-host readback',P.stat().st_size,'bytes; conditional targets total',sum(v[key]['next_frozen_cohort_targets'].values()))
