from pathlib import Path
import sys,json,datetime,shutil,traceback
b=Path('C:/Projects/TimeLearnerWorker');tool=b/'source-physical-DATA-tools-only-bb31';sys.path.insert(0,str(tool));sys.dont_write_bytecode=True
r={'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'tool':str(tool),'tool_exists':tool.is_dir(),'local_free_bytes':shutil.disk_usage(b).free}
try:
 from Scripts.StructTrain.TimeLearner.external_archive import _configured_root,_root
 a=_root(_configured_root(None));marker=json.loads((a/'archive.root.json').read_bytes())
 r['archive']={'resolved_root':str(a),'marker':marker,'free_bytes':shutil.disk_usage(a).free,'identity_verified':True}
except BaseException as e:r['archive_access_error']={'reason':str(e),'type':type(e).__name__}
p=b/'jobs/windows-branch-count-two-sweeps-g2/train/native/train_stopped_summary.json'
if p.is_file()and p.stat().st_size<64*1024**2:
 v=json.loads(p.read_bytes());r['summary']={'bytes':p.stat().st_size,'keys':list(v),'metadata':[]}
 def walk(value,prefix='',depth=0):
  if not isinstance(value,dict)or depth>3:return
  for key,child in value.items():
   path=prefix+'/'+key
   if isinstance(child,dict):
    if depth<3:walk(child,path,depth+1)
   elif isinstance(child,list):
    if any(s in key for s in ['parameters','lengths','synapses','resistances']):
     if len(child)<=8:r['summary']['metadata'].append({'path':path,'value':child})
   elif any(s in key.lower()for s in ['revision','sha256','outcome','reason','kind','schema_version','execution']):
    if not isinstance(child,str)or len(child)<256:r['summary']['metadata'].append({'path':path,'value':child})
 walk(v)
 r['summary']['metadata']=r['summary']['metadata'][:120]
print(json.dumps(r))
