from pathlib import Path
import ast,hashlib,json,os,subprocess,sys
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=json.loads((T/'tl-current-SDK-scalar-mode-gate-source-20261205.json').read_bytes())['request']
job='M40-neuron-scalar-mode-current4-20261205-r1';D=T/('tl-control-'+job);assert not D.exists();D.mkdir()
w=(T/'tl_legacy_lifecycle_candidate_gate_worker_20261205.py').read_text('utf8')
w=w.replace("result['inventory']['observed']==20","result['inventory']['observed']==len(q['expected_test_ids'])")
start=w.index(' artifacts=[]');end=w.index('\nexcept BaseException',start)
w=w[:start]+''' artifacts=[]
 for prefix in q['expected_artifact_prefixes']:
  matches=list((N/'gate').rglob(prefix+'_preserved_model.json'))
  if result['assertion_status']=='passed':req(len(matches)==1,'scalar_mode_preserved_graph_artifact_missing:'+prefix)
  for path in matches:artifacts.append(dict(prefix=prefix,preserved_model=file_record(path)))
 fixture=S/q['test_fixture']['path'];req(file_record(fixture)['sha256']==q['test_fixture']['sha256'],'scalar_mode_compiled_fixture_changed')
 req(_source_snapshot(S,q['sdk_root_commit'])==source_before and _source_snapshot(A,q['actor_commit'])==actor_before,'scalar_mode_frozen_sources_changed');guard()
 write('terminal.json',dict(execution='completed',validity='valid_native_scalar_mode_current_source_result',assertion_status=result['assertion_status'],observed_tests=result['inventory']['observed'],failed_test_ids=result['inventory']['failed_test_ids'],native_gate=file_record(O/'native-result.json'),native_closure=file_record(O/'native-closure.json'),preserved_graph_artifacts=artifacts,source_closure=runtime['source_closure'],fixture=file_record(fixture),source_runtime_not_updated=True,all_scoped_contracts_passed=result['assertion_status']=='passed',new_scientific_Train=False,whole_plan_complete=False))
'''+w[end:]
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode('utf8'))
q={k:old[k]for k in('base','actor','actor_commit','sdk_source','sdk_root_commit','pulse_commit','build_readback','build_unit')}
ids=['NativeModelBuilder.'+topology+'Scalar'+str(f)for f in(2000,20000)for topology in('Classic','Branch')]
path='Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp';body=subprocess.check_output(['git','-C',str(R),'show','HEAD:'+path]);blob=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD:'+path],text=True).strip()
q.update(kind='timelearner_declared_current_scalar_neuron_mode_gate',schema_version=1,job_id=job,unit='tl-'+job,native_output='/home/user/TimeLearnerCadenceOutputs/'+job,worker_sha256=hashlib.sha256(w.encode('utf8')).hexdigest(),expected_test_ids=ids,expected_artifact_prefixes=[t+'_'+str(f)+'_N0_cold_mode1_learner1_inputs2'for f in(2000,20000)for t in('Classic','Branch')],test_fixture=dict(root_commit='1533e5ebdf7c72ceedaed9295f01f0ab7b67b641',path=path,blob=blob,sha256=hashlib.sha256(body).hexdigest()),purpose='Original plan neuron StructureBuildMode1/learner1 on both topologies and2k/20k: first real assigned-burst observation, learned Rs/heterogeneous C and node identity survive forced Build/Reset/UnInit/Init. Current Core61e76 after builder/graph-admission/lifecycle changes; oldOctA3 actual29/29 on bothhosts credited separately, not repeated wholesale. No cold scientific training or new Cartesian campaign.',prior_evidence=dict(source='Docs/StructTrain/TimeLearner/NativeModelBuilder.validation.json',actual_original_A3_XML_read_on_Elder=True,original_source_root='c1f90650bf7e5e01b848fbb5a278950ae927e641',PulseLib='37e8cc47a50712daf98186dae933836b7218a974',Rdk='8846c1423ab13a24e3ebfdce786ce85b6a9fc0d6',tests_per_host=29,all_passed=True,current_builder_and_Rdk_differ=True,old_proof_not_discarded=True),acceptance='All4 exact IDs run without failures/skips, complete real first/final probe and preserved model artifacts, unchanged SDK/runtime/source and closed actual process group; otherwise retain explicit refusal/failure without automatic repeat.')
(D/'request.json').write_bytes((json.dumps(q,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
v=control_dispatch('17',q['base'],job,D,memory=10*1024**3,wall=2160,transport_timeout=55)
(T/('tl-'+job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
