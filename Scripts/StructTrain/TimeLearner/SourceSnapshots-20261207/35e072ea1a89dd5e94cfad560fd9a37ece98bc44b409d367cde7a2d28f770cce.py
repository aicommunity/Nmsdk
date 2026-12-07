from pathlib import Path
import os,sys,json,shutil,hashlib,ast,subprocess
T=Path(os.environ['TEMP']).resolve(); R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path[:0]=[str(R),str(T)]
from tl_remote_api_20261130 import control_dispatch
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.validation import package_fingerprint,fixture_fingerprint

commit='cd04b86193cd559f45dd337c1e461ed2a0338573'
job='Elder-inhibition-launch-four-actual-regressions-20261203-r1'
B='/home/user/timelearner-refactor'; C=B+'/requests/'+job
A=B+'/operators/inhibition-launch-'+commit[:12]+'-20261203'
D=T/(job+'-controls'); D.mkdir()
projection=build_projection(R,commit,['Scripts/StructTrain/TimeLearner/','Scripts/__init__.py','Scripts/StructTrain/__init__.py'],D/'source.pack')
projection['pack']['path']='source.pack'
(D/'projection.json').write_text(json.dumps(projection,indent=2)+'\n','utf8')
raw=subprocess.check_output(['git','-C',str(R),'show',commit+':Scripts/StructTrain/TimeLearner/git_source_restore.py'])
(D/'restore.py').write_bytes(raw)
F=D/'corpus'; F.mkdir()
for folder,source in [('segment-ei','Win14-inhibition-Branch-Ns-Gen-segei-20261203-r2'),('next-segment','Win8-inhibition-Branch-Rs-Gen-nextseg-20261203-r2')]:
 P=F/folder;P.mkdir()
 for name in ('request.json','worker.py','console-runtime.json','accepted-gate.json','Linux-enabled-input0.csv'):
  shutil.copyfile(T/(source+'-controls')/name,P/name)
shutil.copyfile(T/'M40-inhibition-Classic-Rs-Gen-nextseg-20261203-r2-controls/request.json',F/'linux-request.json')
count,fp=fixture_fingerprint(F,'**/*.*')
module='Scripts.StructTrain.TimeLearner.tests.test_inhibition_launch_actual_assets.ActualLaunchAssets'
names=['test_complete_actual_assets','test_missing_trace_rejected_before_Native','test_other_actual_case_trace_rejected','test_separate_Linux_and_nested_Windows_memory']
suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=job,package_fingerprint=package_fingerprint(),modules=[module],expected_test_ids=[module+'.'+n for n in names],fixtures={'TIMELEARNER_INHIBITION_LAUNCH_CORPUS':dict(pattern='**/*.*',files=count,fingerprint=fp)})
(D/'suite.json').write_text(json.dumps(suite,indent=2)+'\n','utf8')
owned=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=job,worker_host='Elder-1',execution_root=B,tool_commit=commit,limits=dict(memory_bytes=2*1024**3,tasks=96,maximum_wall_seconds=600),disk=dict(minimum_free_bytes=1536*1024**2,maximum_output_bytes=64*1024**2),operation=dict(kind='python-controller-validation',source=dict(path=A,commit=commit),suite=dict(path=C+'/suite.json',sha256=hashlib.sha256((D/'suite.json').read_bytes()).hexdigest()),fixtures={'TIMELEARNER_INHIBITION_LAUNCH_CORPUS':C+'/corpus'}))
(D/'owned-request.json').write_text(json.dumps(owned,indent=2)+'\n','utf8')
worker='''from pathlib import Path
import sys,json,hashlib,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
log=(C/'launcher.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
 sys.path.insert(0,str(C));from restore import restore_repository
 result=restore_repository(Path(q['actor']),json.loads((C/'projection.json').read_bytes()),C)
 (C/'source-restored.json').write_text(json.dumps(result,indent=2)+'\\n','utf8')
 sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.owned_python_job import run
 raise SystemExit(run(C/'owned-request.json'))
except BaseException:
 traceback.print_exc();raise
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(unit='tl-'+job,job_id=job,actor=A,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
result=control_dispatch('11',B,job,D,memory=3*1024**3,wall=900,cpu_quota_percent=100)
(T/(job+'-dispatch.json')).write_text(json.dumps(result,indent=2),'utf8')
print(json.dumps(dict(dispatch=result,source=commit,selected_files=projection['selected_files'],fixture_files=count,expected_tests=4,Native_calls=0)))
