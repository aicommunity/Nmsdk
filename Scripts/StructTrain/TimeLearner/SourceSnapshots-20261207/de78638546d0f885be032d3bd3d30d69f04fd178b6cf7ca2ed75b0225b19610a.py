from pathlib import Path
import os,sys,json,ast,hashlib,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote,control_dispatch

def elder_audit():
 source='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/M40-inhibition-Classic-Ns-Gen-segei-20261203-r1'
 s=r'''from pathlib import Path
import sys,json
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
S=Path(SOURCE);closed=inspect(S/'train/process/contained');assert closed['all_processes_closed']
process=json.loads((S/'train/process/result.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes())
assert process['execution']=='completed' and process['runtime_provenance']=='loaded_files_captured' and process['all_processes_closed']
r=dict(source=str(S),process=file_record(S/'train/process/result.json'),execution=file_record(S/'train/native/execution.json'),job=file_record(S/'train-job.json'),source_group=closed,snapshot_records=[file_record(p)for p in sorted((S/'train/native').glob('train_physical_model_data*.json'))])
print(json.dumps(dict(binding=r,training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],model_revision=ex['model_revision'])))
'''.replace('SOURCE',repr(source))
 binding=remote('accepted-order-ClassicNs-SegEI-source-binding','17',s)
 (T/'tl-ClassicNs-SegEI-source-binding-20261203.json').write_text(json.dumps(binding,indent=2)+'\n','utf8')
 prior=T/'Elder-inhibition-ClassicRs-NextSeg-retained-full-audit-20261203-r1-controls'
 job='Elder-inhibition-ClassicNs-SegEI-retained-full-audit-20261203-r1';D=T/(job+'-controls');D.mkdir()
 q=json.loads((prior/'request.json').read_bytes());q.update(job_id=job,unit='tl-'+job,source=source,source_binding=binding['binding'],source_training_outcome=binding['training_outcome'],source_completed_boundary=binding['completed_boundary'])
 worker=(prior/'worker.py').read_bytes();ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker);q['worker_sha256']=hashlib.sha256(worker).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 r=control_dispatch('11',q['base'],job,D,memory=6*1024**3,wall=7800)
 (T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 return dict(ip='11',audit=r,source_outcome=binding['training_outcome'])

def worker4_gallery():
 job='Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r1';D=T/(job+'-controls');D.mkdir()
 q=json.loads((T/'Worker4-inhibition-three-models-independent56-gallery112-20261203-r2-controls/request.json').read_bytes())
 actor=json.loads((T/'Worker4-actual80-LT-readable-signal-zoom-20261203-r2-controls/request.json').read_bytes())
 q.update(job_id=job,unit='tl-'+job,kind='timelearner_closed_inhibition40_independent_reader_and_gallery',actor=actor['actor'],actor_commit=actor['actor_commit'],expected_restored_members=2438,expected_observations=40,expected_figure_sets=80)
 q.pop('preserved_preparation_refusal',None)
 AR=q['archive']+'/experiments/2026-12-03/'
 q['catalogues']=[dict(worker='Win8',record=dict(path=AR+'Win8-inhibition-BranchRs-NextSeg-complete-primary-20261203.json',sha256='4a54e21e2db65750e7f7c4f847da78a448d40f3e0551a0f79e43d473801d0024',size=15670),members=1440,case_ids=['Branch-Rs-Gen-next_segment']),
 dict(worker='Win14',record=dict(path=AR+'Win14-inhibition-BranchNs-SegEI-complete-primary-20261203.json',sha256='87407c64426b29baa4aa53711592338047c43f00c7fb912943397bcdc8104ec5',size=18448),members=998,case_ids=['Branch-Ns-Gen-segment_ei'])]
 worker=(T/'tl-inhibition-56-gallery-worker-20261203.py').read_text('utf8')
 worker=worker.replace("row['training_outcome']=='invalid_observation'", "row['training_outcome'] in ('invalid_observation','budget_exhausted')")
 worker=worker.replace("mode='NextSeg'if'next_segment'in case else'NextSeg + SegEI'", "mode='NextSeg'if'next_segment'in case else'SegEI'")
 worker=worker.replace('2731','2438').replace('56','40').replace('112','80').replace("len(plan['cases'])==7","len(plan['cases'])==5").replace("len(prepared['cases'])==7","len(prepared['cases'])==5")
 start=worker.index(" (P/'index.html').write_text(");end=worker.index(" write(P/'summary.json')",start) if " write(P/'summary.json')" in worker[start:] else worker.index(" write(P/'summary.json',",start)
 worker=worker[:start]+" (P/'index.html').write_text('<!doctype html><html lang=\"ru\"><meta charset=\"utf-8\"><title>Branch: NextSeg и SegEI</title><h1>Branch: NextSeg и SegEI</h1><p>Все40 наблюдений: Ns/SegEI даёт1 TP,2 FP,5 TN, ранний целевой выход253мс при последнем импульсе480мс; Rs/NextSeg даёт NonSeparable и молчание при пороге100. Исходные Train остановлены с invalid_observation и budget_exhausted соответственно. Same-Matrix не является независимым Test. Показаны реальные входы, все участки сомы, LT-потенциал, порог и события.</p><a href=\"soma/index.html\">Участки сомы и входы</a><a href=\"lt_potential/index.html\">LT-потенциал и события</a></html>','utf8')\n"+worker[end:]
 ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker.encode());q['worker_sha256']=hashlib.sha256(worker.encode()).hexdigest()
 (D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 r=control_dispatch('4',q['base'],job,D,memory=8*1024**3,wall=18600)
 (T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 return dict(ip='4',reader_and_figures=r,expected_observations=40,new_Native_calls=0)

if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
  for f in concurrent.futures.as_completed([ex.submit(elder_audit),ex.submit(worker4_gallery)]):
   try:print(json.dumps(f.result()),flush=True)
   except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
