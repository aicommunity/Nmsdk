from pathlib import Path
import sys,os,json,hashlib,ast,concurrent.futures,importlib.util,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
sp=importlib.util.spec_from_file_location('prev',T/'tl-next-inhibition-evaluations-20261203.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
def one(src):
 oldjob='win'+src['ip']+'-inhibition-retained-scientific-primary-20261203-r2';old=T/(oldjob+'-prepare-controls');job=oldjob[:-2]+'r3';D=T/(job+'-prepare-controls');D.mkdir();w=(old/'worker.py').read_text('utf8');needle="  source_cases.append(dict(case_id=role,";assert w.count(needle)==1;new="""  phase_records=[dict(phase='Train',process_result=file_record(Train/'train/process/result.json'))]
  for phase_name in ('baseline','confirmation','Test'):
   proc=O/(role+'-'+phase_name)/'process-result.json'
   if proc.exists():
    value=json.loads(proc.read_bytes())
    if not value['all_processes_closed']:raise ValueError('retained_scientific_phase_not_closed')
    phase_records.append(dict(phase=phase_name,process_result=file_record(proc)))
  source_cases.append(dict(phases=phase_records,case_id=role,""";w=w.replace(needle,new);ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode());q=json.loads((old/'bootstrap.json').read_bytes());q.update(job_id=job,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),retained_archive_wait_refusals=q['retained_archive_wait_refusals']+[oldjob],preserved_previous_failure='source_cases required phases list; actual Train/baseline/confirmation/Test process records supplied; no scientific rerun');(D/'bootstrap.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 for n in ('archive-template.json','external_archive_selected.py','start-hidden-python-task.ps1'):shutil.copyfile(old/n,D/n)
 launch=json.loads((old/'launch.json').read_bytes());launch.update(task_name='TimeLearner-'+job+'-prepare',worker_script=q['base']+'/controls/'+job+'-prepare/worker.py',worker_sha256=q['worker_sha256']);(D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8');p=pack_controls(D,'Complete required phase-closure inventory for actual retained inhibition results');p.update(base=q['base'],job_id=job);r=remote(job+'-dispatch',src['ip'],prev.dispatch.replace('PAYLOAD',repr(p)),py=src['python']+' -X utf8',timeout=55);(T/(job+'-dispatch.json')).write_text(json.dumps(dict(dispatch=r,bootstrap=q),indent=2),'utf8');return r
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,s)for s in prev.configs]):
  try:print(json.dumps(f.result()))
  except Exception as e:print(repr(e))
