from pathlib import Path
import os,sys,json,hashlib,ast,subprocess,importlib.util
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T))
spec=importlib.util.spec_from_file_location('hidden_dispatch_support',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
e=json.loads((T/'tl-cycle-Win8-BranchNs-closed-recognition-timing-20261201-20261130.json').read_bytes());assert e['rc']==0;v=json.loads(e['stdout']);source=v['cases']['tau_h0_cquarter']['Test']
old=json.loads((T/'branch-ns-cpair-recognition-win8-20261201-r2-controls/request.json').read_bytes())
j='branch-ns-quarter-cadence32-parallel4-win8-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=(R/'Scripts/StructTrain/TimeLearner/windows_parallel_frozen_cadence.py').read_bytes();ast.parse(w,feature_version=(3,13));(D/'worker.py').write_bytes(w)
q=dict(kind='timelearner_windows_parallel_frozen_cadence',schema_version=1,job_id=j,base='D:/Projects/TimeLearnerWorker',actor=old['actor'],actor_commit=old['actor_commit'],python='C:/Python313/python.exe',runtime=old['runtime'],source_job=source['source_job'],source_terminal=source['terminal'],model_revision=source['model_revision'],threshold=source['threshold'],original_training_outcome=source['source_training_outcome'],concurrency=4,memory_bytes=14*1024**3,child_memory_bytes=2560*1024**2,native_memory_bytes=1024**3,maximum_output_bytes=24*1024**3,minimum_free_bytes=32*1024**3,maximum_wall_seconds=82800,native_wall_seconds=7200,worker_sha256=hashlib.sha256(w).hexdigest(),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(support.hidden_dispatch('8',q['base'],j,D,q['actor'],q['python']),ensure_ascii=False))
