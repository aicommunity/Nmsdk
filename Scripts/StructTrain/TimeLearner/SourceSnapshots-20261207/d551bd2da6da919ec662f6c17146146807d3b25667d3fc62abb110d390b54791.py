from pathlib import Path
import base64,hashlib,importlib.util,json,subprocess,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-candidate-cap-tools-win-dp6';sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert hashlib.sha256(observer.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';sp=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
def git(root,*args):
 p=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.autocrlf=false','-C',str(root),*args],capture_output=True,timeout=25,creationflags=subprocess.CREATE_NO_WINDOW)
 if p.returncode:raise RuntimeError(json.dumps(dict(command=list(args),returncode=p.returncode,stderr=p.stderr.decode(errors='replace'))))
 return p.stdout.decode().strip()
try:
 old=b/'controls/Classic-candidate-cap-pair-dp11';assert not live(api,k,json.loads((old/'owner.json').read_bytes()))and(old/'exception.json').exists()
 assert not(b/'jobs/classic-n0-length4-cap8-dp11').exists()and not(b/'jobs/classic-n0-length4-cap24-dp11').exists()
 assert git(s,'rev-parse','HEAD')=='67b095ea914f6df83b4bbfb052b67ce939a7c3c5'and not git(s,'status','--porcelain','--ignore-submodules=all')
 bundle=b/'incoming-candidate-cap-dp6/tools-v2.bundle';raw=base64.b64decode('IyB2MiBnaXQgYnVuZGxlCi02N2IwOTVlYTkxNGY2ZGY4M2I0YmJmYjA1MmI2N2NlOTM5YTdjM2M1IERlY2xhcmUgbWF0Y2hlZCBDbGFzc2ljIGNhbmRpZGF0ZS1jYXAgZXhwZXJpbWVudCBhbmQgY29sZCBncmFwaCBjaGVja3MKMTc3Y2MzNmRmMDJjYWYzM2FmODU5ODUyYmM3ZWY0ZTE0ZmI3ZGRlYSBIRUFECgpQQUNLAAAAAgAAAAaXEHiclYtLasQwEAX3OkXvQ4L+smAIk3VO0S09ewy2bBwZ5vgxc4PZParq9QOgPBhnRQYzwPgEiboG8OhsTDZL8tARAZLVzgdap5hE56vIxo+xjoMTLzKKDlZiKsgucyquBMVnf2wH/Sx4stBt59e4TyvPy1fZ1m8yKYcQrPOJPrTTWl10nXvHey/1C+x0tvLgNqFS4Vbnyh2fhXcS/sMyN5CcdUKnFZ0vycSlnMdVqX+9s1Iy8QKJFFaotfzdFnLbXW5M2AkBQa1Zj3icASEA3v+fDJ8MsKcDFOpg6VhklFeXSkxA3rCXl4IWd0jVs7sDZAL8Ww7L/wLh4kwoALn+06AwSeh+beV+P+RU83icmyg0UUjNxAAIFIJLikqTS0KKEjPzGCQn7Lm76Mq3aUWPVondDuZlSk45u3ij2msOAKDvE5qmAnicMzEAAoWQzNxUn9TEorzUIoaY+3Ofvd0ZeX/afYdbtZEey74tj7gEACR9EiPxAo6Nm7h4xSMFc9nQKWIjWSIsRhnneJx7WPSwaMMfVRHfx6qbWjx9t71tlte4JO2tWdqwtGOzgFqgMAAdVw7q9wTY4azOeh8ckNN3r2wUh9VSMiZgwXicAUcAuP/jjQGbjwGwuTkNKGV4dGVuc2lvbiBvcpPROCGTcAkEk48lBpOTIB4CIT2TOh8bkyMQEpObIBeTckEak/A0CJNAQQmzyDkbDa42GIyyAZz5y4zYoq8vAp1dkmXSST2MIg==',validate=True);assert hashlib.sha256(raw).hexdigest()=='bbf5bcc606bfe58cff67a26bd6d5c66c3875e7d6d2e2eda2cbea6a0a55220772'
 with bundle.open('xb')as f:f.write(raw)
 git(s,'fetch','--no-tags',str(bundle),'HEAD');git(s,'checkout','-b','codex/timelearner-candidate-cap-tools-v2','177cc36df02caf33af859852bc7ef4e14fb7ddea')
 assert not git(s,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')and git(sdk,'rev-parse','HEAD')=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'and not git(sdk,'status','--porcelain','--ignore-submodules=all')
 print(json.dumps(dict(kind='timelearner_candidate_cap_inactive_tools_updated',tool_root=git(s,'rev-parse','HEAD'),previous_setup_error_preserved=True,previous_native_cases_not_started=True,existing_native_SDK_unchanged=True,source=str(s))))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
