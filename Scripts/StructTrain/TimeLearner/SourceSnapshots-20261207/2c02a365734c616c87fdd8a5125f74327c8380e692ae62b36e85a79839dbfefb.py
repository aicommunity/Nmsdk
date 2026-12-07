from pathlib import Path
import ast,os,sys,json,hashlib,copy
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');Droot=R/'Docs/StructTrain/TimeLearner'
source=ast.parse((T/'tl-dispatch-Windows-finite-native-acceptance-20261202.py').read_text('utf8'))
assignment=next(n for n in source.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='worker'for v in n.targets))
worker=ast.literal_eval(assignment.value)
old='from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags,runtime_content_identity,digest_json,verify_runtime'
new='from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags,runtime_content_identity,digest_json\nfrom Scripts.StructTrain.TimeLearner.process_runner import verify_runtime'
assert worker.count(old)==1;worker=worker.replace(old,new,1);ast.parse(worker)
fn=copy.deepcopy(next(n for n in source.body if isinstance(n,ast.FunctionDef)and n.name=='prepare'))
for n in ast.walk(fn):
 if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='update':
  for k in n.keywords:
   if k.arg=='source':k.value=ast.Subscript(value=ast.Name(id='q',ctx=ast.Load()),slice=ast.Constant(value='actor'),ctx=ast.Load())
ast.fix_missing_locations(fn);exec(compile(ast.Module(body=[fn],type_ignores=[]),'<controlled dispatch helper>','exec'),globals())
doc=json.loads((Droot/'FiniteRemainingNativeChecks-20261202.json').read_bytes())
q14=json.loads((T/'tl-finite-native-acceptance-14-20261202-dispatch.json').read_bytes())['request']
q14['job_id']='win14-physical-snapshot-r6-native18-20261202-r3';q14['task_name']='TimeLearner-Win14-physical-r6-native18-20261202-r3';q14['output_root']=q14['worker_root']+'/jobs/'+q14['job_id']
q14['previous_attempt']='win14-physical-snapshot-r6-native18-20261202-r2: ImportError in bootstrap before any Native; full log retained; corrected import validated on exact source.'
q8=dict(doc['Windows8']);q8['job_id']='win8-finite-lifecycle-transfer15-20261202-r2';q8['task_name']='TimeLearner-Win8-finite-transfer15-20261202-r2';q8['output_root']=q8['worker_root']+'/jobs/'+q8['job_id']
q8['previous_attempt']='win8-finite-lifecycle-transfer15-20261202: no Task created, launcher absent from compiled SDK; exact actor helper exists and is used. Control files and transport failure retained.'
reader=(T/'Jump12-physical-before-history-native18-20261202-r6-controls/reader.py').read_bytes()
prepared=[('14',q14,*prepare('14',q14,reader)),('8',q8,*prepare('8',q8))]
doc['follow_up_after_zero_Native_bootstrap_failures']=dict(Windows14=q14,Windows8=q8,new_requirements_added=False,mathematical_conditions_unchanged=True,corrected_imports_verified_in_actual_python=True)
(Droot/'FiniteRemainingNativeChecks-20261202.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
for ip,q,D,p,s in prepared:
 launch=remote('finite-native-acceptance-repaired-'+ip+'-20261202-dispatch',ip,s,py=q['python_executable']+' -X utf8',timeout=90)
 value=dict(request=q,launch=launch);(T/('tl-finite-native-acceptance-repaired-'+ip+'-20261202-dispatch.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(dict(host=ip,job=q['job_id'],launch=launch),ensure_ascii=False))
