from pathlib import Path
import os,sys,json,hashlib,ast,importlib.util,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
observed=json.loads(json.loads((T/'tl-cycle-Win8-audited-Ns-Cpair-source-20261201-20261130.json').read_bytes())['stdout'])
assert observed['source_controller_live']is False and observed['audit_controller_live']is False
j='branch-ns-cpair-recognition-win8-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=(R/'Scripts/StructTrain/TimeLearner/windows_audited_pair_recognition.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
(D/'patterns.json').write_bytes((T/'Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201-r2-controls/patterns.json').read_bytes())
B='D:/Projects/TimeLearnerWorker';A=B+'/source-report-cache-timing-4188fa7749db-20261201'
q=dict(kind='timelearner_windows_audited_pair_recognition',schema_version=1,job_id=j,base=B,actor=A,actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',runtime=observed['runtime'],cases=observed['cases'],worker_sha256=hashlib.sha256(w).hexdigest(),patterns_sha256=hashlib.sha256((D/'patterns.json').read_bytes()).hexdigest(),python='C:/Python313/python.exe',source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),memory_bytes=16*1024**3,child_memory_bytes=7*1024**3,native_memory_bytes=4*1024**3,maximum_output_bytes=16*1024**3,minimum_free_bytes=32*1024**3,maximum_wall_seconds=43200,native_wall_seconds=7200)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8')
print(json.dumps(mod.hidden_dispatch('8',B,j,D,A,q['python']),ensure_ascii=False))
