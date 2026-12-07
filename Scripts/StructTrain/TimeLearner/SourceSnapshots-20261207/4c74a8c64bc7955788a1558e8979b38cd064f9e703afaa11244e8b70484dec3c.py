from pathlib import Path
import os,json,hashlib,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
fleet=json.loads((T/'tl-fleet-further-parallel-20261201-a1.json').read_bytes())
io=json.loads((T/'tl-parallel-capacity-io-readonly-20261201.json').read_bytes())
reservations=json.loads((T/'tl-parallel-reservations-current-20261202.json').read_bytes())
followup=json.loads((T/'tl-parallel-capacity-followup-20261202.json').read_bytes())
assert len(fleet['workers'])==len(io['workers'])==6
assert all(r['access']=='ok'for r in fleet['workers']+io['workers']+reservations+followup)
workers=[]
for row in fleet['workers']:
 name=row['name'];v=row['observation'];e=next(r['observation']for r in io['workers']if r['name']==name)
 item=dict(name=name,address=row['address'],fleet_sample_UTC=v['UTC'],logical_cpus=v['cpu']['logical_cpus'],native_processes=row['native_processes'],
   CPU_busy_percent=v['cpu']['busy_percent'],memory_total_bytes=v['memory']['total_bytes'],memory_available_bytes=v['memory']['available_bytes'],
   default_worker_disk=v['disk'],IO_sample_UTC=e['UTC'])
 if 'counters'in e:
  c=e['counters'];item.update(physical_cores=sum(p['NumberOfCores']for p in c['processors']),volumes=c['volumes'],physical_disk_counters=c['disks'],
   Native_process_memory=[p for p in c['processes']if p['name'].startswith('NeuroModelerCon')])
 else:
  item.update(physical_cores=e['physical_cores'],sample_seconds=e['sample_seconds'],cpu_iowait_percent=e['cpu_iowait_percent'],disks=e['disks'],
   block_io=e['block_io'],network=e['network'],io_pressure=e['io_pressure'],memory_pressure=e['memory_pressure'],
   owned_process_memory=[dict(pid=pid,name=p['name'],rss_bytes=p['rss'],memory_current=p['limits']['memory.current'],memory_peak=p['limits']['memory.peak'],memory_max=p['limits']['memory.max'],memory_events=p['limits']['memory.events'])for pid,p in e['processes'].items()])
 q=next((r['observation']for r in reservations if r['name']==name),None)
 if q:item['current_reservation']=dict(capacity=q['capacity'],reserved=q['reserved'],held=[dict(job_id=l['job_id'],demands=l['demands'])for l in q['held']],source_progress=q['files'])
 z=next((r['observation']for r in followup if r['name']==name),None)
 if z:item['followup']=z
 workers.append(item)
assert sum(w['native_processes']for w in workers)==15
def rec(p):return dict(name=p.name,size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
out=dict(kind='timelearner_further_parallel_capacity_assessment',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 read_only_measurements=True,existing_jobs_reconfigured=False,new_Native_calls=0,new_scientific_verdict=None,workers=workers,
 interpretation=dict(current_total_Native=15,capacity_and_IO_throughput_are_distinct=True,steady_Calculate_not_whole_Train_memory=True,
  current_Jump12_aggregate_memory_bytes=16*1024**3,per_case_Python_memory_bytes=1024**3,per_case_Native_memory_bytes=1024**3,controller_memory_bytes=2*1024**3,
  current_Jump12_maximum_concurrency_from_limits=7,current_Win8_declared_concurrency=4,
  next_frozen_cohort_targets=dict(Elder=[2],M40=[4,5],Win14=[7],Win8=[7],Jump12=[7,11],Worker4=[2]),
  next_targets_are_not_current_admissions=True,maximum_retained_output_is_per_whole_cohort=True,
  Elder_short_IO_spike_not_persistent_saturation=True,Windows_single_counter_read_not_sustained_IO_benchmark=True),
 source_scripts=[rec(T/n)for n in ['tl-parallel-capacity-io-readonly-20261201.py','tl-parallel-reservations-and-closed-peaks-20261202.py','tl-parallel-capacity-followup-20261202.py']],
 source_code_files=[rec(R/'Scripts/StructTrain/TimeLearner'/n)for n in ['fleet_status.py','linux_parallel_frozen_orders.py','windows_parallel_frozen_cadence.py']],
 limits=['Samples are short and do not determine sustained or worst-case IO throughput.',
 'Linux RSS and cgroup memory.peak differ; Windows working set and private committed memory differ.',
 'Current cgroup peaks for active Train do not establish its future peak during export/history serialization.',
 'Fleet default disk path is not necessarily the actual calculation-output volume.',
 'A target for the next cohort does not authorize changing an existing request or bypassing the Main lease.'])
p=D/'FurtherParallelism-20261202.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
for w in workers:
 disks=w.get('disks')or[]
 print(json.dumps(dict(name=w['name'],physical=w['physical_cores'],logical=w['logical_cpus'],native=w['native_processes'],free_RAM_GiB=round(w['memory_available_bytes']/1024**3,1),free_worker_GiB=round(w['default_worker_disk']['free_bytes']/1024**3,1),other_volumes=[dict(path=x['path'],free_GiB=round(x['free_bytes']/1024**3,1))for x in disks]),ensure_ascii=False))
print(json.dumps(dict(saved=str(p),size=p.stat().st_size)))
