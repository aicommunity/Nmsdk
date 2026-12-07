from pathlib import Path
import os,sys,ast,importlib.util,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));sp=importlib.util.spec_from_file_location('next_inhibition',T/'tl-next-inhibition-evaluations-20261203.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
old="rt=json.loads(Path(sourceq['runtime']['path']).read_bytes());";new="runtime_source=B/'controls'/b['source_job']/'console-runtime.json';assert file_record(runtime_source)['sha256']==sourceq['runtime_sha256'];rt=json.loads(runtime_source.read_bytes());";assert m.worker.count(old)==1;m.worker=m.worker.replace(old,new);ast.parse(m.worker,feature_version=(3,10))
def one(ip):
 q=dict(m.configs[0 if ip=='14'else 1]);q['restore_actor']=False
 if ip=='14':q.update(source_job='Win14-inhibition-Classic-Rs-Gen-segei-20261203-r1',role='Classic-Rs-Gen-segment_ei',job_id='win14-inhibition-classicrs-segei-recognition-20261203-r1')
 else:q.update(source_job='Win8-inhibition-Branch-Rs-Preinh2_5-both-20261203-r1',role='Branch-Rs-Preinh2_5-both',job_id='win8-inhibition-branchrs-preinh-both-recognition-20261203-r1')
 return dict(ip=ip,recognition=m.one(q))
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,'14'),ex.submit(one,'8')]):
  try:print(json.dumps(f.result()),flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
