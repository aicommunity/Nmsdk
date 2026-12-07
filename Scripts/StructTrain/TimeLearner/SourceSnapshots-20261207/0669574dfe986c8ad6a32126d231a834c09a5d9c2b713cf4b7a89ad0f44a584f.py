from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback
sys.dont_write_bytecode=True
b=Path('C:/Projects/TimeLearnerWorker');tool=b/'source-windows-training-resources-fg7';proof=b/'readbacks/windows-training-resources6-fg7';head='d2287267563119e3d99fd5c932ca2a3a1cca5df9';env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
def run(args,**kw):
 r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=kw.pop('timeout',180),env=env,creationflags=subprocess.CREATE_NO_WINDOW,**kw);assert r.returncode==0,(r.returncode,r.stderr.decode(errors='replace')[-2000:]);return r.stdout
def git(*a,data=None):return run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','submodule.recurse=false','-C',str(tool),*a],input=data)
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2);f.write('\n')
try:
 assert not tool.exists()and not proof.exists();tool.mkdir();proof.mkdir();(proof/'prepare.py').write_text(sys.stdin.read()if False else 'Source preparation command is retained in the local operational record.\n');git('init','-q');git('config','core.autocrlf','false');git('remote','add','origin','https://github.com/aicommunity/Nmsdk.git');git('fetch','--no-tags','--filter=blob:none','--depth=1','origin',head);git('sparse-checkout','init','--no-cone');git('sparse-checkout','set','--no-cone','--stdin',data=b'/Scripts/\n');git('checkout','--detach',head);assert git('rev-parse','HEAD').decode().strip()==head
 sys.path.insert(0,str(tool));from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 _source_snapshot(tool,head);python=b/'downloads/tools/python/python-3.14.2-x64-1/python.exe';assert hashlib.sha256(python.read_bytes()).hexdigest()=='fda7026477256845afab371e354c4d512896665f1761939cb5887d0a9dec257a';args=[str(python),'-B','-X','utf8','-m','unittest','-v','Scripts.StructTrain.TimeLearner.tests.test_count_training_resources'];r=subprocess.run(args,cwd=tool,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120,env=env,creationflags=subprocess.CREATE_NO_WINDOW);(proof/'unit-tests.log').write_bytes(r.stdout);text=r.stdout.decode('utf-8',errors='replace');assert r.returncode==0 and 'Ran 6 tests'in text and 'skipped'not in text,text[-3000:];_source_snapshot(tool,head)
 result=dict(kind='timelearner_windows_training_resources_validation',schema_version=1,passed=True,cases=6,source_root=head,source=str(tool),command=args,returncode=r.returncode,log_sha256=hashlib.sha256(r.stdout).hexdigest(),scientific_job_changed=False,native_models_executed=False,actual_backend_preflight_with_v2_pending=True,scientific_verdict=None);write(proof/'terminal.json',result);print(json.dumps(result))
except BaseException as e:
 x=dict(operation_error=str(e),traceback=traceback.format_exc());print(json.dumps(x))
 if proof.exists()and not(proof/'failure.json').exists():write(proof/'failure.json',x)