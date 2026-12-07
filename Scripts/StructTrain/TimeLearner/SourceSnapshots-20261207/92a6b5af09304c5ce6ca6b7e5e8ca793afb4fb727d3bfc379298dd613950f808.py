from pathlib import Path
import json,subprocess,traceback
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-candidate-cap-tools-win-dp6';sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21'
def git(root,*args):
 p=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.autocrlf=false','-C',str(root),*args],capture_output=True,timeout=25,creationflags=subprocess.CREATE_NO_WINDOW)
 return dict(returncode=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace'))
try:
 r=dict(kind='timelearner_fresh_tool_worktree_checkout_diagnostic',source_HEAD=git(s,'rev-parse','HEAD'),source_status=git(s,'status','--porcelain','--untracked-files=all','--ignore-submodules=all'),SDK_HEAD=git(sdk,'rev-parse','HEAD'),SDK_status=git(sdk,'status','--porcelain','--untracked-files=all','--ignore-submodules=all'),source_existing_files=len(list((s/'Scripts').rglob('*.py'))))
 for name in ['source_status','SDK_status']:
  lines=r[name]['stdout'].splitlines();r[name]['line_count']=len(lines);r[name]['stdout']='\n'.join(lines[:20])
 print(json.dumps(r))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
