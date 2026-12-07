from pathlib import Path
import sys,os,json,traceback,ctypes,datetime,hashlib,copy
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');actor=b/'source-data-conversion-diagnostic-fn34';head='1e605fd6ef8dba76a42970739805d454a2411734';c=b/'controls/branch-a71-conversion-diagnostic-resume-fn37';sys.path.insert(0,str(actor));log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(path,value):
 with path.open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p;k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;v=[ctypes.c_ulonglong()for _ in range(4)];assert k.GetProcessTimes(k.GetCurrentProcess(),*[ctypes.byref(x)for x in v]);write(c/'owner.json',dict(pid=os.getpid(),creation_filetime=str(v[0].value),executable=sys.executable,task='TimeLearner-Branch-a71-conversion-resume-fn37'))
 from Scripts.StructTrain.TimeLearner.prepared_physical_study import _actor
 from Scripts.StructTrain.TimeLearner import prepared_physical_export as export
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 _actor(actor,head);prior=b/'controls/branch-a71-conversion-diagnostic-launch-fn34';api,kernel=_kernel();assert not live(api,kernel,json.loads((prior/'owner.json').read_bytes()));plan=json.loads((prior/'plan.json').read_bytes());assert not Path(plan['output']).exists();prepared=Path(plan['controls']);assert(prepared/'specification.json').is_file();write(c/'resume-boundary.json',dict(completed_preparation=str(prepared),original_controller_closed=True,native_operation_not_previously_started=True,retained_original_driver_failure=str(prior/'failure.json')))
 original=json.loads((b/'jobs/branch-a71-source-fn19/restored/model.json').read_bytes());expected=original['source_recognition_data'];name=plan['job_id'];export.run(prepared)
 actual=json.loads((b/'jobs'/name/'native/model.json').read_bytes());details=[];different=0
 def compact(x):
  if isinstance(x,str)and len(x)>160:return dict(type='string',characters=len(x),sha256=hashlib.sha256(x.encode()).hexdigest())
  if isinstance(x,(dict,list)):return dict(type=type(x).__name__,length=len(x))
  return x
 def diff(a,z,path=''):
  global different
  if type(a)in(int,float)and type(z)in(int,float)and a==z:return
  if type(a)!=type(z):different+=1;details.append(dict(path=path,expected=compact(a),actual=compact(z)))if len(details)<40 else None
  elif isinstance(a,dict):
   for key in sorted(a.keys()|z.keys()):
    if key not in a or key not in z:
     different+=1
     if len(details)<40:details.append(dict(path=path+'/'+key,missing_from='expected'if key not in a else'actual'))
    else:diff(a[key],z[key],path+'/'+key)
  elif isinstance(a,list):
   if len(a)!=len(z):
    different+=1
    if len(details)<40:details.append(dict(path=path,expected_length=len(a),actual_length=len(z)))
   for i,(x,y)in enumerate(zip(a,z)):diff(x,y,path+'/'+str(i))
  elif a!=z:
   different+=1
   if len(details)<40:details.append(dict(path=path,expected=compact(a),actual=compact(z)))
 diff(expected,actual)
 def storage(model):return {i['name']:i['snapshot']['identity']for i in model['neuron']['class_definitions']}
 # These are diagnostic observations only; document equality remains enforced by native import.
 same={key:expected[key]==actual[key]for key in ('model_revision','parameters','configuration','configuration_text','conversion_spec','conversion_record','source_model_data','dataset')};same['graph']=expected['neuron']['graph']==actual['neuron']['graph']
 result=dict(kind='timelearner_Windows8_native_conversion_difference_diagnostic',schema_version=1,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),native_conversion_completed=True,new_recognition_document_created=True,original_document_modified=False,original_recognition_sha256=expected['sha256'],new_recognition_sha256=actual['sha256'],different_leaf_values_or_shapes=different,first40_differences=details,field_equalities=same,all_native_checks_retained=True,model_response_equivalence_claimed=False,scientific_verdict=None);write(c/'difference-report.json',result);write(c/'controller-terminal.json',dict(execution='completed',native_conversion_completed=True,scientific_verdict=None))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));traceback.print_exc();raise