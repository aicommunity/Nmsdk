from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=json.loads((T/'branch-rs-balanced-short16-parallel4-jump12-20261201-r2-controls/request.json').read_bytes())
gate='Jump12-long-balanced-parallel7-admission-20261201';G=T/(gate+'-controls/request.json');raw=G.read_bytes()
j='branch-rs-balanced-long16-parallel7-jump12-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=(R/'Scripts/StructTrain/TimeLearner/linux_parallel_frozen_orders.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
q={k:v for k,v in old.items()if k not in ['preflight_receipts','preserved_metadata_wrapper_failure','recovery_scope']}
q.update(schema_version=3,cadence='long',job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256(w).hexdigest(),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),completed_case_reuse={},concurrency=7,worker_memory_bytes=1024**3,design_gate_request=dict(path=old['base']+'/requests/'+gate+'/request.json',size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),native_launch_rule='New long-step balanced predecessor controls, no new training or threshold selection. Wait for 18 exact source/admission tests and free ordinary Main lease. Finish first two valid cases with actual limits before widening to seven; do not repeat already completed short conditions.',comparison_short_terminal=dict(path=old['base']+'/readbacks/'+old['job_id']+'/terminal.json',size=176353,sha256='da1396123afe13824dbfba1bd7f2d73b14b59f84134c920be509b86d54016d05'),planned_aggregate_memory_bytes=16*1024**3)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('12',q['base'],j,D,memory=q['controller_memory_bytes'],wall=217000),ensure_ascii=False))
