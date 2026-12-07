import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import sys,json,xml.etree.ElementTree as ET
from pathlib import Path
A=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
B=Path('/media/user/Data/TimeLearnerRefactor');job='M40-legacy-growth-routing-original-reproduction-20261204-r2';O=B/'readbacks'/job;W=Path('/home/user/TimeLearnerCadenceOutputs')/job/'regression';q=json.loads((B/'requests'/job/'request.json').read_bytes())
assert inspect(W/'process/contained')['all_processes_closed']
gate=json.loads((O/'native-result.json').read_bytes());assert gate['validity']=='valid'and gate['assertion_status']=='failed'
inv=audit_junit(W/'native.xml',q['test_ids'],full_names=True);assert inv==gate['inventory']and set(inv['failed_test_ids'])==set(q['test_ids'])
runtime=json.loads(Path(q['runtime_manifest']['path']).read_bytes());assert file_record(Path(q['runtime_manifest']['path']))==q['runtime_manifest'];verify_runtime(runtime)
assert runtime['additional_fixture_Git']==q['fixture_Git']
cases=[]
for mode in ['Ns','Rs']:
 case=next(c for c in ET.parse(W/'native.xml').getroot().iter('testcase')if c.get('name')=='Classic'+mode);failure=case.find('failure');assert failure is not None and 'growth_routing_stale_or_missing_generator_input' in ''.join(failure.itertext())
 witnesses=[]
 for p in sorted((W/'native/legacy-growth-routing'/mode).glob('routing-*.json'),key=lambda p:int(p.stem.split('-')[-1])):
  x=json.loads(p.read_bytes());identity=x['identity'];assert identity['valid']and identity['sha256']==canonical_model_sha256(identity['model'])
  actual={v['target'][2:-6]for v in identity['model']['bindings']if v.get('kind')=='stimulus_port'and v.get('source')=='burst'and '.ExcSynapse' in v['target']and v['target'].endswith(':Input')}
  assert actual==set(x['actual'])and set(x['extra'])==actual-set(x['expected'])and set(x['missing'])==set(x['expected'])-actual
  witnesses.append(dict(record=file_record(p),model_time=x['model_time'],model_revision=identity['sha256'],expected=len(x['expected']),actual=len(actual),extra=x['extra'],missing=x['missing'],foreign_control_attached=x['foreign_control_attached']))
 assert len(witnesses)>=5 and not any(v['extra']or v['missing']for v in witnesses[:-1])and witnesses[-1]['model_time']==8.704 and witnesses[-1]['extra']==['Dendrite1_9.ExcSynapse1']and not witnesses[-1]['missing']
 cases.append(dict(normalization=mode,witnesses=witnesses))
assert inspect(W/'process/contained')['all_processes_closed']
print(json.dumps(dict(kind='timelearner_original_growth_defect_independent_readback',schema_version=1,execution='completed',validity='confirmed_actual_legacy_growth_defect',cases=cases,gate=file_record(O/'native-result.json'),junit_inventory=inv,fixture_Git=q['fixture_Git'],runtime_manifest=q['runtime_manifest'],all_processes_closed=True,original_postprocessor_error=json.loads((O/'failure.json').read_bytes())['reason'],recovery_field='identity.model.bindings',new_Native_calls=0,new_scientific_Train_credit=False,primary_archive_published=False,scientific_verdict=None)))
'''
r=remote('legacy-growth-R2-production-identity-reader-20261204','17',s,timeout=55);(T/'tl-legacy-growth-R2-production-identity-reader-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
print(json.dumps(dict(validity=r['validity'],cases=[dict(mode=x['normalization'],checkpoints=len(x['witnesses']),last=x['witnesses'][-1])for x in r['cases']],new_Native_calls=r['new_Native_calls'],all_processes_closed=r['all_processes_closed'])))
