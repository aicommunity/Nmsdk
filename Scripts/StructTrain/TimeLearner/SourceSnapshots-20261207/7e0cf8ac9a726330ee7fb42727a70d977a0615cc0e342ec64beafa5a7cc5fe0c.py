from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,hashlib
B=Path('/home/user/timelearner-refactor');O=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-ClassicNs-quarter-geometry8-only-20261202');P=O/'geometry8-train';N=P/'native';p=N/'execution.json';q=json.loads(p.read_bytes())
artifacts={r['path']:r for r in q['artifacts']};package=q['package_path'];r=artifacts[package]
record=dict(path=str(N/package),size=r['bytes'],sha256=r['sha256'])
print(json.dumps(dict(source=str(P),native=str(N),execution_record=dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()),execution={k:v for k,v in q.items()if k in ['kind','schema_version','execution','training_outcome','completed_boundary','model_revision','model_ticks','model_time_begin','model_time_end','native_execution_counts','source_measurements','terminal_selection','terminal_boundary']},package=record,package_exists=(N/package).is_file(),job_path=str(N/'job.json'),process_directory=str(P/'process'),summary_files={n:(N/n).stat().st_size for n in ['train_stopped_summary.json','train_learned_summary.json']if(N/n).is_file()})))
'''
r=remote('geometry8-exact-source-20261202','11',s,timeout=45)
(T/'tl-geometry8-exact-source-20261202.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(r,ensure_ascii=False))
