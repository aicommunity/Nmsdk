from pathlib import Path
import os,sys,json,hashlib,ast,importlib.util,subprocess
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
j='branch-ns-cpair-full-audit-cohort-win8-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=(R/'Scripts/StructTrain/TimeLearner/windows_closed_pair_audit.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
B='D:/Projects/TimeLearnerWorker';A=B+'/source-report-cache-timing-4188fa7749db-20261201'
q=dict(kind='timelearner_windows_closed_pair_audit',schema_version=1,job_id=j,base=B,actor=A,actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',source_controls=B+'/controls/branch-ns-asymrm-C1nF-Cquarter-cold-pair-win8-20261201',source_commit='bb33d5cc48c1b7ab9e68ec9717c5c0de77aacd89',worker_sha256=hashlib.sha256(w).hexdigest(),python='C:/Python313/python.exe',source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),maximum_wall_seconds=10800,minimum_free_bytes=32*1024**3,maximum_output_bytes=128*1024**2,memory_bytes=14*1024**3,child_memory_bytes=8*1024**3)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8')
print(json.dumps(mod.hidden_dispatch('8',B,j,D,A,q['python']),ensure_ascii=False))
