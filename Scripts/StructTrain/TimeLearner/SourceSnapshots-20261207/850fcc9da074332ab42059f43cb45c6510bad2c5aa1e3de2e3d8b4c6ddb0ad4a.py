from pathlib import Path
import json,subprocess,traceback
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';source=b/'source-candidate-cap-tools-win-dp6'
try:
 r=dict(kind='timelearner_candidate_cap_local_Git_delivery_diagnostic',source_exists=source.exists(),source_entries=[p.name for p in source.iterdir()]if source.is_dir()else[])
 for label,args in [('source_repository',['git','-C',str(sdk),'rev-parse','--show-toplevel','--git-common-dir']),('source_clone_dry_metadata',['git','-C',str(sdk),'rev-parse','--is-shallow-repository'])]:
  p=subprocess.run(args,capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW);r[label]=dict(returncode=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace'))
 if not source.exists():
  p=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.autocrlf=false','clone','--shared','--no-checkout',str(sdk),str(source)],capture_output=True,timeout=35,creationflags=subprocess.CREATE_NO_WINDOW);r['clone']=dict(returncode=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace'));r['source_exists_after']=source.exists()
 print(json.dumps(r))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
