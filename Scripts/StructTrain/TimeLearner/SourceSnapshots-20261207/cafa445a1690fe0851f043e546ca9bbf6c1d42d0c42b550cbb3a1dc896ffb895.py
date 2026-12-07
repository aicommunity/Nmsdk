from pathlib import Path
import ast, hashlib, json, os, re, shutil, subprocess, sys
T=Path(os.environ['TEMP']).resolve()
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
P=Path('E:/Science-Repo/pulselib-physical-before-history')
sys.path[:0]=[str(R),str(T)]
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from tl_remote_api_20261130 import control_dispatch
job='Jump12-physical-before-history-native18-20261202-r5'
old=T/'Jump12-physical-before-history-native10-20261202-r4-controls'
D=T/(job+'-controls')
assert not D.exists()
shutil.copytree(old,D,ignore=shutil.ignore_patterns('.git','root.pack','pulse.pack'))
q=json.loads((D/'request.json').read_bytes())
q.update(job_id=job,unit='timelearner-'+job,
    predecessor_output='/home/user/Nmsdk-experiments/readbacks/Jump12-physical-before-history-native10-20261202-r4',
    predecessor_unit='timelearner-Jump12-physical-before-history-native10-20261202-r4.service',
    predecessor_invocation_id='852db68a27914625a0ec82db7ec5f68b')
v=q['variants']['snapshot']
v.update(source='/home/user/Nmsdk-operators/physical-before-history-r5-20261202',
    build='/home/user/Nmsdk-builds/'+job+'/snapshot/build',
    runtime='/home/user/Nmsdk-builds/'+job+'/snapshot/runtime')
v['root_commit']=subprocess.check_output(['git','-C',str(R),'rev-parse','codex/timelearner-physical-before-history-sdk-20261202'],text=True).strip()
v['pulse_commit']=subprocess.check_output(['git','-C',str(P),'rev-parse','HEAD'],text=True).strip()
assert v['pulse_commit']=='aff4a110f98ed760cedb5aa772f797137981eb60'
receipts={}
for name,repo,commit in [('root',R,v['root_commit']),('pulse',P,v['pulse_commit'])]:
    previous=json.loads((old/(name+'-projection.json')).read_bytes())
    projection=build_projection(repo,commit,previous['prefixes'],D/(name+'.pack'))
    projection['pack']['path']=name+'.pack'
    (D/(name+'-projection.json')).write_text(json.dumps(projection,indent=2)+'\n','utf8')
    target=T/('physical-snapshot-r5-'+name+'-offline-receiver-20261202')
    assert not target.exists()
    receipts[name]=restore_repository(target,projection,D)
cpp=(R/'Tests/Integration/Libraries/Test_PulseLib_PhysicalModelData.cpp').read_text('utf8')
q['expected_test_ids']=['NativePhysicalSnapshot.'+x for x in re.findall(r'TEST\(NativePhysicalSnapshot,\s*(\w+)\)',cpp)]
assert len(q['expected_test_ids'])==len(set(q['expected_test_ids']))==18
reader=(D/'reader.py').read_text('utf8')
assert reader.count('result.testsRun==4')==1
(D/'reader.py').write_text(reader.replace('result.testsRun==4','result.testsRun==5'),'utf8')
worker=(D/'worker.py').read_text('utf8')
assert worker.count("reader['testsRun']==4")==1
(D/'worker.py').write_text(worker.replace("reader['testsRun']==4","reader['testsRun']==5"),'utf8')
plan=json.loads((D/'source-plan.json').read_bytes())
plan.update(job_id=job,root_commit=v['root_commit'],pulse_commit=v['pulse_commit'],offline_restore=receipts,
    previous_attempt=dict(job_id='Jump12-physical-before-history-native10-20261202-r4',
        build_exit=0,native_observed=10,native_passed=0,native_failed=10,
        diagnosed_reason='experiment run_id was incorrectly compared with session run_id'),
    scope='Separate root experiment identity from actual session identity; 18 native roundtrip cases including C0 and M=1/4/5, plus five real-corpus Python checks. No scientific Train.')
(D/'source-plan.json').write_text(json.dumps(plan,indent=2)+'\n','utf8')
for name in ('worker.py','reader.py'):
    ast.parse((D/name).read_text('utf8'),feature_version=(3,10))
q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name not in ('worker.py','request.json')}
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('12',q['base'],job,D,memory=q['controller_memory_bytes'],wall=210000,transport_timeout=160,cpu_quota_percent=200)
value=dict(request=q,launch=launch)
(T/'tl-physical-snapshot-native18-dispatch-20261202-r5.json').write_text(json.dumps(value,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,root=v['root_commit'],pulse=v['pulse_commit'],expected_native=18,expected_python=5,launch=launch)))
