from pathlib import Path
import json,subprocess,traceback
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';source=b/'source-candidate-cap-tools-win-dp6';bundle=b/'incoming-candidate-cap-dp6/tools.bundle'
def git(root,*args):
 p=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.autocrlf=false','-C',str(root),*args],capture_output=True,timeout=35,creationflags=subprocess.CREATE_NO_WINDOW)
 if p.returncode:raise RuntimeError(json.dumps(dict(command=list(args),returncode=p.returncode,stderr=p.stderr.decode(errors='replace'))))
 return p.stdout.decode().strip()
try:
 assert not source.exists()and git(sdk,'rev-parse','HEAD')=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'
 git(sdk,'fetch','--no-tags',str(bundle),'HEAD');git(sdk,'worktree','add','--no-checkout','-b','codex/timelearner-candidate-cap-tools',str(source),'67b095ea914f6df83b4bbfb052b67ce939a7c3c5')
 git(source,'sparse-checkout','init','--cone');git(source,'sparse-checkout','set','Scripts')
 assert git(source,'rev-parse','HEAD')=='67b095ea914f6df83b4bbfb052b67ce939a7c3c5'and not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 assert git(sdk,'rev-parse','HEAD')=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'and not git(sdk,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 print(json.dumps(dict(kind='timelearner_candidate_cap_sparse_worktree_delivery',source=str(source),tool_root=git(source,'rev-parse','HEAD'),existing_sdk_HEAD_and_files_unchanged=True,common_Git_metadata_extended_only=True,new_native_execution=False,worker_tests_not_yet_executed=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc(),new_native_execution=False)))
