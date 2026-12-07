from pathlib import Path
import argparse,hashlib,json,sys,traceback
def main():
 p=argparse.ArgumentParser();p.add_argument('--controls',required=True);a=p.parse_args();c=Path(a.controls);spec=json.loads((c/'specification.json').read_bytes());s=Path(spec['source']);sys.path.insert(0,str(s));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.windows_process import execute
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,audit_execution
 from Scripts.StructTrain.TimeLearner.runtime import source_closure
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 out=Path(spec['output']);out.mkdir(exist_ok=False);runtime=load(Path(spec['runtime']));initial=source_closure(s);assert initial==runtime['source_closure'] and initial['root']['head']==spec['source_root']
 def write(path,v):path.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
 def run(mode,path,destination,wall,memory):
  destination.mkdir();native=destination/'native';job=load(path);validate_job(mode,job)
  result=execute(runtime,['--timelearner-'+mode,str(path),'--timelearner-output',str(native)],Path(runtime['executable']['path']).parent,destination/'process',memory_bytes=memory,maximum_processes=128,maximum_wall_seconds=wall,lock_file=out.parent.parent/'locks/worker.lock',cooperative_capture=True);write(destination/'process-result.json',result)
  assert result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured'
  if result['execution']!='completed':raise RuntimeError('native_'+mode+'_'+result['execution'])
  audit=audit_execution(mode,native,job);write(destination/'audit.json',audit);return load(native/'execution.json')
 try:
  for smoke in spec['smokes']:
   path=c/smoke['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==smoke['sha256'];root=out/smoke['name'];root.mkdir();run('preflight',path,root/'preflight',900,4*1024**3);e=run('train',path,root/'train',900,4*1024**3);assert e['completed_boundary']==smoke['completed'] and e['package_path']
  write(out/'Console-smokes-accepted.json',dict(actual_Console_Train_cases=2,completed_and_stopped=True,scientific_verdict=None))
  job=c/'science-job.json';run('preflight',job,out/'science-preflight',900,8*1024**3);write(out/'science-started.json',dict(job_sha256=spec['science_job_sha256'],search_wall_seconds=spec['search_wall_seconds'],native_wall_seconds=spec['native_wall_seconds'],scientific_verdict=None));e=run('train',job,out/'science-train',spec['native_wall_seconds'],spec['native_memory_bytes']);assert source_closure(s)==initial
  write(out/'terminal.json',dict(execution_checked=True,training_outcome=e['training_outcome'],completed_boundary=e['completed_boundary'],package_path=e['package_path'],scientific_verdict=None,whole_plan_complete=False));return 0
 except BaseException as e:
  write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));return 2
if __name__=='__main__':raise SystemExit(main())
