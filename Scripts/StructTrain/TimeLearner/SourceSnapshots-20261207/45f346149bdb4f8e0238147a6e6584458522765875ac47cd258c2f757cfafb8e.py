from pathlib import Path
import os,sys,json,ast,hashlib,importlib.util,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote,pack_controls
sp=importlib.util.spec_from_file_location('prev',T/'tl-next-inhibition-evaluations-20261203.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
old=T/'win14-inhibition-segei-complete-primary-20261203-r1-prepare-controls'
q=json.loads((old/'bootstrap.json').read_bytes());job='win8-inhibition-branchrs-preinh-both-complete-primary-20261203-r1';src=prev.configs[1]
D=T/(job+'-prepare-controls');D.mkdir();w=(old/'worker.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
q.update(job_id=job,base=src['base'],actor=src['base']+'/source-single-recognition-ec6877dc31d5-20261203',cases=[dict(case_id='Branch-Rs-Preinh2_5-both',source_job='Win8-inhibition-Branch-Rs-Preinh2_5-both-20261203-r1',audit_job='win8-inhibition-branchrs-preinh-both-recognition-20261203-r1-audit',recognition_job='win8-inhibition-branchrs-preinh-both-recognition-20261203-r1')],catalogue_relative_path='experiments/2026-12-03/Win8-inhibition-BranchRs-PreinhBoth-complete-primary-20261203.json',worker_sha256=hashlib.sha256(w).hexdigest(),retained_archive_wait_refusals=[])
q.pop('preserved_previous_failure',None)
(D/'bootstrap.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
for n in ('archive-template.json','external_archive_selected.py','start-hidden-python-task.ps1'):shutil.copyfile(old/n,D/n)
launch=json.loads((old/'launch.json').read_bytes());launch.update(task_name='TimeLearner-'+job+'-prepare',python_executable=src['python'],worker_script=q['base']+'/controls/'+job+'-prepare/worker.py',worker_sha256=q['worker_sha256'],working_directory=q['actor'],controller_user=src['user'])
(D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8')
p=pack_controls(D,'Preserve full Branch Rs PSI stopped model Train and actual frozen Test without Native repetition');p.update(base=q['base'],job_id=job)
r=remote(job+'-dispatch','8',prev.dispatch.replace('PAYLOAD',repr(p)),py=src['python']+' -X utf8')
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
