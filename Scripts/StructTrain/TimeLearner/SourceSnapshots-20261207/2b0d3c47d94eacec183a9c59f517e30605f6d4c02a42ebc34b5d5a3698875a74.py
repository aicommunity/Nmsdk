from pathlib import Path
import os,sys,json,ast,hashlib,importlib.util,shutil,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
sp=importlib.util.spec_from_file_location('prev',T/'tl-next-inhibition-evaluations-20261203.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
def one(ip):
 old=T/'win14-inhibition-segei-complete-primary-20261203-r1-prepare-controls';q=json.loads((old/'bootstrap.json').read_bytes())
 if ip=='14':
  job='win14-inhibition-preinh-both-complete-primary-20261203-r1';q['cases']=[dict(case_id='Branch-Ns-Preinh2_5-both',source_job='Win14-inhibition-Branch-Ns-Preinh2_5-both-20261203-r1',audit_job='win14-inhibition-branchns-preinh-both-recognition-20261203-r1-audit',recognition_job='win14-inhibition-branchns-preinh-both-recognition-20261203-r1')];catalogue='Win14-inhibition-BranchNs-PreinhBoth-complete-primary-20261203.json';src=prev.configs[0]
 else:
  job='win8-inhibition-segei-complete-primary-20261203-r1';q['cases']=[dict(case_id='Branch-Rs-Gen-segment_ei',source_job='Win8-inhibition-Branch-Rs-Gen-segei-20261203-r1',audit_job='win8-inhibition-branchrs-segei-recognition-20261203-r1-audit',recognition_job='win8-inhibition-branchrs-segei-recognition-20261203-r1')];catalogue='Win8-inhibition-BranchRs-SegEI-complete-primary-20261203.json';src=prev.configs[1]
 D=T/(job+'-prepare-controls');D.mkdir();w=(old/'worker.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
 q.update(job_id=job,base=src['base'],actor=src['base']+'/source-single-recognition-ec6877dc31d5-20261203',catalogue_relative_path='experiments/2026-12-03/'+catalogue,worker_sha256=hashlib.sha256(w).hexdigest(),retained_archive_wait_refusals=[])
 q.pop('preserved_previous_failure',None);(D/'bootstrap.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 for name in ['archive-template.json','external_archive_selected.py','start-hidden-python-task.ps1']:shutil.copyfile(old/name,D/name)
 launch=json.loads((old/'launch.json').read_bytes());launch.update(task_name='TimeLearner-'+job+'-prepare',python_executable=src['python'],worker_script=q['base']+'/controls/'+job+'-prepare/worker.py',worker_sha256=q['worker_sha256'],working_directory=q['actor'],controller_user=src['user'])
 (D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8');p=pack_controls(D,'Preserve complete new closed inhibition case without scientific repetition');p.update(base=q['base'],job_id=job)
 r=remote(job+'-dispatch',ip,prev.dispatch.replace('PAYLOAD',repr(p)),py=src['python']+' -X utf8');(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');return dict(ip=ip,archive=r)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
  for f in concurrent.futures.as_completed([ex.submit(one,'14'),ex.submit(one,'8')]):
   try:print(json.dumps(f.result()),flush=True)
   except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
