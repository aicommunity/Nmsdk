from pathlib import Path
import os,sys,json,hashlib,ast,importlib.util,subprocess
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
observed=json.loads(json.loads((T/'tl-cycle-Win14-benchmark-exact-runtime-20261201-20261130.json').read_bytes())['stdout'])
j='console-parallel-1-2-4-7-win14-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=(R/'Scripts/StructTrain/TimeLearner/windows_parallel_console_benchmark.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
B='C:/Projects/TimeLearnerWorker';A=B+'/source-generated-catalogue-20261130'
q=dict(kind='timelearner_windows_native_parallel_benchmark',schema_version=1,job_id=j,base=B,actor=A,actor_commit=observed['actor_head'],runtime=observed['runtime'],source_job=observed['source_job'],worker_sha256=hashlib.sha256(w).hexdigest(),python='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),concurrency_levels=[1,2,4,7],memory_bytes=10*1024**3,child_memory_bytes=1024**3,native_memory_bytes=512*1024**2,maximum_output_bytes=2*1024**3,minimum_free_bytes=32*1024**3,maximum_wall_seconds=7200,maximum_case_wall_seconds=1200)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8')
print(json.dumps(mod.hidden_dispatch('14',B,j,D,A,q['python']),ensure_ascii=False))
