from pathlib import Path
import json,subprocess,traceback
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-candidate-cap-tools-win-dp6';sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21'
def git(root,*args):
 p=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.autocrlf=false','-C',str(root),*args],capture_output=True,timeout=35,creationflags=subprocess.CREATE_NO_WINDOW)
 if p.returncode:raise RuntimeError(json.dumps(dict(command=list(args),returncode=p.returncode,stderr=p.stderr.decode(errors='replace'))))
 return p.stdout.decode().strip()
try:
 assert s.resolve().parent==b.resolve()and s.name=='source-candidate-cap-tools-win-dp6'and not list((s/'Scripts').rglob('*.py'))
 assert git(s,'rev-parse','HEAD')=='67b095ea914f6df83b4bbfb052b67ce939a7c3c5'
 assert not git(sdk,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 git(s,'-c','core.sparseCheckout=true','-c','core.sparseCheckoutCone=true','read-tree','--reset','-u','HEAD')
 assert not git(s,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 assert git(sdk,'rev-parse','HEAD')=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'and not git(sdk,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 print(json.dumps(dict(kind='timelearner_candidate_cap_source_ready',source=str(s),tool_root=git(s,'rev-parse','HEAD'),python_files=len(list((s/'Scripts').rglob('*.py'))),initial_empty_index_populated=True,SDK_HEAD_and_files_unchanged=True,new_native_execution=False)))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc(),new_native_execution=False)))
