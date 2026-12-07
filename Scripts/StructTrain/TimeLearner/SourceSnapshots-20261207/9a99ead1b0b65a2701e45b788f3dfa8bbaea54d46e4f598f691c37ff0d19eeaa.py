from pathlib import Path
import hashlib,json,subprocess,traceback
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';source=b/'source-candidate-cap-tools-win-dp6';bundle=b/'incoming-candidate-cap-dp6/tools.bundle'
def git(root,*args):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.autocrlf=false','-C',str(root),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
try:
 assert not source.exists()and hashlib.sha256(bundle.read_bytes()).hexdigest()=='aa9322f7018d085be16b9924658cb354600fd74dfb850369e3125c6d53aaa75e'
 assert git(sdk,'rev-parse','HEAD')=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'
 git(sdk,'bundle','verify',str(bundle))
 subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.autocrlf=false','clone','--shared','--no-checkout',str(sdk),str(source)],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
 git(source,'config','gc.auto','0');git(source,'config','maintenance.auto','false');git(source,'config','core.autocrlf','false')
 git(source,'fetch',str(bundle),'HEAD');git(source,'sparse-checkout','init','--cone');git(source,'sparse-checkout','set','Scripts');git(source,'checkout','-b','codex/timelearner-candidate-cap-tools','67b095ea914f6df83b4bbfb052b67ce939a7c3c5')
 assert git(source,'rev-parse','HEAD')=='67b095ea914f6df83b4bbfb052b67ce939a7c3c5'and not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 assert git(sdk,'rev-parse','HEAD')=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'
 print(json.dumps(dict(kind='timelearner_candidate_cap_tools_isolated_delivery',source=str(source),tool_root=git(source,'rev-parse','HEAD'),bundle_sha256='aa9322f7018d085be16b9924658cb354600fd74dfb850369e3125c6d53aaa75e',existing_native_sdk_unchanged=True,new_native_execution=False,worker_tests_not_yet_executed=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
