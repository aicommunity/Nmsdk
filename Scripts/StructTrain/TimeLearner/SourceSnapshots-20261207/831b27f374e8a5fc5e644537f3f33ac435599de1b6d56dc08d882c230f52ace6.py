from pathlib import Path
import ast,hashlib,json,os,subprocess,sys
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T))
from tl_remote_api_20261130 import control_dispatch
job='M40-legacy-lifecycle-bool-baseline-fixture-build-20261205-r1';D=T/(job+'-controls');assert not D.exists();D.mkdir()
name='Tests/Integration/Libraries/Test_PulseLib_LegacyLifecycleReturn.cpp'
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
fixture=subprocess.check_output(['git','-C',str(R),'show',head+':'+name]);assert fixture==(R/name).read_bytes()
w=(T/'tl-cold-comparison-build-worker-20261204.py').read_text('utf8');assert w.count("destination=runtime/'Test_PulseLib_ColdComparison'")==1
w=w.replace("destination=runtime/'Test_PulseLib_ColdComparison'","destination=runtime/'Test_PulseLib_LegacyLifecycleReturn'")
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode());(D/'fixture.cpp').write_bytes(fixture)
terminal=json.loads((T/'tl-legacy-lifecycle-base-SDK-inventory-20261205.json').read_bytes())['terminal']
H=terminal['home_root'];closure=terminal['source_closure'];assert closure['Libraries/Nmsdk-PulseLib']['head']=='0d5b55f94c74cc952d93a796c633671ae7a39fc5'
q=dict(kind='timelearner_isolated_legacy_lifecycle_baseline_fixture_build',schema_version=1,job_id=job,unit='tl-'+job,base='/media/user/Data/TimeLearnerRefactor',actor='/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204',actor_commit='485c2ee51047cc7fc4931d96ce7c1eb20835f9a1',sdk_source=H+'/source',sdk_root_commit=closure['root']['head'],sdk_source_closure=closure,old_build=H+'/build',old_runtime=H+'/runtime',build_output='/home/user/TimeLearnerCadenceOutputs/'+job,fixture_Git=dict(repository='https://github.com/aicommunity/Nmsdk.git',commit=head,path=name,blob=subprocess.check_output(['git','-C',str(R),'rev-parse',head+':'+name],text=True).strip(),sha256=hashlib.sha256(fixture).hexdigest()),fixture_sha256=hashlib.sha256(fixture).hexdigest(),worker_sha256=hashlib.sha256(w.encode()).hexdigest(),purpose='Compile only the declared12 real storage/lifecycle controls against immutable pre-fix Core (0d5 tree equals accepted025). Native execution and the expected old failures are a separate owned gate. No old sources/build/cache/runtime or scientific results change.')
(D/'request.json').write_bytes((json.dumps(q,indent=2)+'\n').encode())
v=control_dispatch('17',q['base'],job,D,memory=9*1024**3,wall=1860)
(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8')
print(json.dumps(dict(job=job,dispatch=v,Native_test_execution_started=False)))
