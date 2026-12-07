import os,json,ast
from pathlib import Path
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');w=(T/'M40-legacy-growth-routing-original-reproduction-20261204-r2-controls/worker.py').read_text('utf8')
lines=w.splitlines();assert lines[0]=='from pathlib import Path';imports='\n'.join(lines[:2]);body='\n'.join(lines[2:])
def change(a,b):
 global body
 assert body.count(a)==1,(a,body.count(a));body=body.replace(a,b)
change("C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())","C=Path(request).resolve(strict=True).parent;q=json.loads((C/'request.json').read_bytes())")
change('from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification','from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit\nfrom Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256')
change("require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'legacy_growth_control_changed')","require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and file_record(C/'controller.py')['sha256']==q['controller_sha256'],'legacy_growth_control_changed')")
change("require(runtime['additional_fixture_Git']==q['fixture_Git'] and source_closure(S)==runtime['source_closure'],'legacy_growth_runtime_sources')",'''require(source_closure(S)==runtime['source_closure'],'legacy_growth_runtime_sources')
 if q['runtime_scope']=='additional_fixture':
  require(runtime['additional_fixture_Git']==q['fixture_Git'],'legacy_growth_additional_fixture_mismatch')
 elif q['runtime_scope']=='full_sdk':
  require(runtime['source_closure']['root']['head']==q['sdk_root_commit']==q['fixture_Git']['commit'] and file_record(S/q['fixture_Git']['path'])['sha256']==q['fixture_Git']['sha256'],'legacy_growth_full_SDK_fixture_mismatch')
 else:require(False,'legacy_growth_runtime_scope')''')
a="lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(S,'read'),(C,'read'),(Path(runtime['executable']['path']).parent,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=5*1024**3,disk_bytes=32*1024**2))"
b="resources=[dict(path=str(p),access=a)for p,a in[(A,'read'),(S,'read'),(C,'read'),(Path(runtime['executable']['path']).parent,'read'),(O,'write')]]\n if q.get('existing_native_output'):resources += [dict(path=q['existing_native_output'],access='read'),dict(path=str(Path(q['existing_native_gate']['path']).parent),access='read')]\n lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=5*1024**3,disk_bytes=32*1024**2))"
change(a,b)
a="require(supported_specification(spec),'legacy_growth_gate_schema');write_json_record(W/'native-specification.json',spec,output_root=W)\n output=W/'regression';groups.append(output/'process/contained');gate=run_native_gate(W/'native-specification.json',output);write('native-result.json',gate)"
b="""require(supported_specification(spec),'legacy_growth_gate_schema')
 if q.get('existing_native_output'):
  output=Path(q['existing_native_output']);record=q['existing_native_gate'];require(file_record(Path(record['path']))==record,'legacy_growth_existing_gate_changed')
  groups.append(output/'process/contained');require(inspect(groups[0])['all_processes_closed'],'legacy_growth_existing_group_live')
  gate=json.loads(Path(record['path']).read_bytes());new_native_calls=0
 else:
  write_json_record(W/'native-specification.json',spec,output_root=W)
  output=W/'regression';groups.append(output/'process/contained');gate=run_native_gate(W/'native-specification.json',output);new_native_calls=1
 write('native-result.json',gate)
 require(audit_junit(output/'native.xml',q['test_ids'],full_names=True)==gate['inventory'],'legacy_growth_junit_changed')"""
change(a,b)
change("v=json.loads(p.read_bytes());require(v['identity']['valid'],'legacy_growth_invalid_model')","v=json.loads(p.read_bytes());require(v['identity']['valid'] and canonical_model_sha256(v['identity']['model'])==v['identity']['sha256'],'legacy_growth_invalid_model')")
change("v['identity']['model']['links']","v['identity']['model']['bindings']")
change("if x.get('source')=='burst'", "if x.get('kind')=='stimulus_port' and x.get('source')=='burst'")
change("all_processes_closed=True,new_scientific_Train_credit=False", "all_processes_closed=True,new_Native_calls=new_native_calls,new_scientific_Train_credit=False")
code='''"""Bounded real legacy growth routing regression and closed-result recovery.

Uses production NativeGate, actual model identities and strict source/runtime
bindings. Expected old assertion failures are defect evidence, never scientific
success. Import has no job execution side effects.
"""\n'''+imports+'\n\ndef run(request):\n'+'\n'.join('    '+line if line else '' for line in body.splitlines())+"\n\nif __name__ == '__main__':\n    run(sys.argv[1])\n"
ast.parse(code,feature_version=(3,10));path=R/'Scripts/StructTrain/TimeLearner/legacy_growth_routing_regression.py';assert not path.exists();path.write_text(code,'utf8')
D=R/'Docs/StructTrain/TimeLearner';proof=json.loads((T/'tl-legacy-growth-R2-production-identity-reader-20261204.json').read_bytes());proof['scope_note']='Old-library defect reproduced and reread without repeating Native. External primary archive and corrected-library acceptance remain pending.'
(D/'LegacyClassicGrowthRoutingOriginalProof-20261204.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'MatchedLegacyGrowthRoutingDefect-20261204.json';d=json.loads(p.read_bytes());d.update(status='runtime_reproduced_fix_in_code_pending_acceptance',regression_original_library='216167ea121ac82ae5d1a28f35633aa6f81d229f',candidate_correction='0d5b55f94c74cc952d93a796c633671ae7a39fc5',original_runtime_proof='LegacyClassicGrowthRoutingOriginalProof-20261204.json',corrected_runtime_acceptance=False,full_corrected_SDK_job='M40-classic-source-routing-full-SDK-20261204-r1');p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(dict(prepared_module=str(path),original_defect_reproduced_in=['Ns','Rs'],candidate_acceptance=False)))
