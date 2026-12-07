from pathlib import Path
import os,sys,json,ast,hashlib,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
v=json.loads((T/'tl-closed-balanced-long16-current-20261202.json').read_bytes());job='Jump12-BranchRs-balanced-long16-Data2-full-primary-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
old=T/'Jump12-BranchRs-balanced-short16-Data2-full-primary-20261201-controls'
for path in ['linux_closed_cadence_data2_archive.py','closed_primary_bundle.py','external_archive.py','tests/test_closed_cadence_data2_archive.py']:
 raw=(R/'Scripts/StructTrain/TimeLearner'/path).read_bytes();ast.parse(raw,feature_version=(3,10));(D/Path(path).name).write_bytes(raw)
raw=(old/'worker.py').read_bytes();ast.parse(raw,feature_version=(3,10));(D/'worker.py').write_bytes(raw)
q=json.loads((old/'request.json').read_bytes());B=q['base'];source=B+'/readbacks/branch-rs-balanced-long16-parallel7-jump12-20261201'
q.update(job_id=job,unit='timelearner-'+job,source=source,source_terminal=v['terminal'],source_unit='timelearner-branch-rs-balanced-long16-parallel7-jump12-20261201.service',source_invocation_id='3f490c24dd764ecca53a632eb628b5e6',source_directories=[source],control_repositories=[dict(path=B+'/requests/branch-rs-balanced-long16-parallel7-jump12-20261201',commit=v['control_commit'])],auxiliary_records=[],worker_sha256=hashlib.sha256(raw).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
print(json.dumps(control_dispatch('12',B,job,D,memory=q['memory_bytes'],wall=196000),ensure_ascii=False))
