from pathlib import Path
import sys,os,json,hashlib,ast,concurrent.futures,importlib.util,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
sp=importlib.util.spec_from_file_location('prev',T/'tl-next-inhibition-evaluations-20261203.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
def one(src):
 oldjob='win'+src['ip']+'-inhibition-retained-scientific-primary-20261203-r1';old=T/(oldjob+'-prepare-controls');job=oldjob[:-2]+'r2';D=T/(job+'-prepare-controls');D.mkdir();w=(old/'worker.py').read_text('utf8');needle='time.monotonic()-begun>1200';assert w.count(needle)==1;w=w.replace(needle,"time.monotonic()-begun>b['maximum_wait_seconds']");needle=' files={};owners=[]';assert w.count(needle)==1;w=w.replace(needle," for name in b['retained_archive_wait_refusals']:roots['publisher-wait-refusal-'+name]=str(B/'controls'/(name+'-prepare'))\n files={};owners=[]");ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode());q=json.loads((old/'bootstrap.json').read_bytes());q.update(job_id=job,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),maximum_wait_seconds=3600,retained_archive_wait_refusals=[oldjob]);(D/'bootstrap.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 for n in ('archive-template.json','external_archive_selected.py','start-hidden-python-task.ps1'):shutil.copyfile(old/n,D/n)
 launch=json.loads((old/'launch.json').read_bytes());launch.update(task_name='TimeLearner-'+job+'-prepare',worker_script=q['base']+'/controls/'+job+'-prepare/worker.py',worker_sha256=q['worker_sha256'],maximum_wall_seconds=12000);(D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8');p=pack_controls(D,'Wait for complete real Test then publish retained source, preserving first wait refusal');p.update(base=q['base'],job_id=job);r=remote(job+'-dispatch',src['ip'],prev.dispatch.replace('PAYLOAD',repr(p)),py=src['python']+' -X utf8',timeout=55);(T/(job+'-dispatch.json')).write_text(json.dumps(dict(dispatch=r,bootstrap=q),indent=2),'utf8');return r
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,s)for s in prev.configs]):
  try:print(json.dumps(f.result()))
  except Exception as e:print(repr(e))
