from pathlib import Path
import ast,hashlib,json,os,sys
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
build='M40-legacy-lifecycle-bool-baseline-fixture-build-20261205-r1';old=json.loads((T/(build+'-controls/request.json')).read_bytes())
job='M40-legacy-lifecycle-bool-baseline-native12-20261205-r1';D=T/(job+'-controls');assert not D.exists();D.mkdir()
w=(T/'tl-cold-comparison-native-gate-worker-20261204.py').read_text('utf8')
assert w.count("result['inventory']['observed']==4")==1
w=w.replace("result['inventory']['observed']==4","result['inventory']['observed']==len(q['expected_test_ids'])")
begin=w.index(' comparisons={}');end=w.index('\nexcept BaseException',begin)
w=w[:begin]+''' req(_source_snapshot(S,q['sdk_root_commit'])==before and _source_snapshot(A,q['actor_commit'])==actor_before,'legacy_lifecycle_baseline_sources_changed');guard()
 failed=set(result['inventory']['failed_test_ids']);expected_failed=set(q['expected_failure_test_ids'])
 write('terminal.json',dict(execution='completed',validity='valid_native_legacy_lifecycle_baseline_observation',native_assertion_status=result['assertion_status'],native_gate=file_record(O/'native-result.json'),compiled_fixture_Git=q['fixture_Git'],production_library_source_closure=runtime['source_closure'],observed_test_count=result['inventory']['observed'],expected_old_failure_count=len(expected_failed),actual_failed_test_ids=sorted(failed),baseline_demonstrated=failed==expected_failed,all_healthy_controls_passed=not(failed-expected_failed),new_Train=False,source_runtime_not_updated=True,scientific_verdict=None))
'''+w[end:]
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode())
spec=json.loads((R/'Docs/StructTrain/TimeLearner/LegacyLifecycleBoolRemainder-20261205.json').read_bytes());ids=spec['declared_production_test_ids'];assert len(ids)==12
q={k:old[k]for k in('base','actor','actor_commit','sdk_source','sdk_root_commit','fixture_Git')}
q.update(kind='timelearner_declared_legacy_lifecycle_baseline_gate',schema_version=1,job_id=job,unit='tl-'+job,build_readback=q['base']+'/readbacks/'+build,build_unit='tl-'+build,native_output='/home/user/TimeLearnerCadenceOutputs/'+job,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),expected_test_ids=ids,expected_failure_test_ids=[x for x in ids if 'FailureIsTyped'in x],purpose='Reproduce8 old failure-reporting defects and verify4 healthy Ns/Rs replays on exact immutable production Core. Expected assertion failures are retained as a valid negative baseline, not a failed scientific Train.')
(D/'request.json').write_bytes((json.dumps(q,indent=2)+'\n').encode());v=control_dispatch('17',q['base'],job,D,memory=10*1024**3,wall=2160)
(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(dict(job=job,dispatch=v,expected_tests=len(ids),expected_old_failures=len(q['expected_failure_test_ids']))))
