from pathlib import Path
import os,sys,json,hashlib,ast,importlib.util,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from Scripts.StructTrain.TimeLearner.rs_search_budget import declare_job
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
j='classic-rs-quarter-budget32-cold-win14-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
original=T/'tl-ClassicRs-quarter-original-cold-Git-20261201'
for n in ['source-job.json','source-initial.json','source-provenance.json']:(D/n).write_bytes((original/n).read_bytes())
for dest,src in [('worker.py','windows_rs_budget_search.py'),('rs_search_budget.py','rs_search_budget.py'),('test_rs_search_budget.py','tests/test_rs_search_budget.py')]:
 raw=(R/'Scripts/StructTrain/TimeLearner'/src).read_bytes();ast.parse(raw,feature_version=(3,10));(D/dest).write_bytes(raw)
factor=dict(kind='timelearner_resistance_search_budget',schema_version=1,maximum_candidates_per_input=32,maximum_probes=320,maximum_wall_seconds=61200,maximum_total_primary_bytes=1024**3)
(D/'factor.json').write_text(json.dumps(factor,indent=2)+'\n','utf-8');job=declare_job(json.loads((D/'source-job.json').read_bytes()),j,factor);(D/'train-job.json').write_text(json.dumps(job,indent=2)+'\n','utf-8')
observed=json.loads(json.loads((T/'tl-cycle-Win14-benchmark-exact-runtime-20261201-20261130.json').read_bytes())['stdout'])
B='C:/Projects/TimeLearnerWorker';A=B+'/source-generated-catalogue-20261130'
q=dict(kind='timelearner_windows_cold_Rs_budget_search',schema_version=1,job_id=j,base=B,actor=A,actor_commit=observed['actor_head'],runtime=observed['runtime'],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),memory_bytes=14*1024**3,native_memory_bytes=8*1024**3,maximum_output_bytes=16*1024**3,minimum_free_bytes=32*1024**3,maximum_wall_seconds=82800,native_wall_seconds=64800)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8')
print(json.dumps(mod.hidden_dispatch('14',B,j,D,A,'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),ensure_ascii=False))
