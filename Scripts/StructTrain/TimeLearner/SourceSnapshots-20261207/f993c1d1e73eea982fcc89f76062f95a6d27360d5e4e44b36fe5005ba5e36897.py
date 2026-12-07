from pathlib import Path
import sys,os,json,subprocess,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');envroot=b/'venvs/report-renderer-20261119-a2';out=b/'jobs/windows-report-environment-a2'
assert b.is_dir() and not envroot.exists() and not out.exists()
out.mkdir(parents=True)
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
provider=Path('C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe');assert provider.is_file()
steps=[]
try:
 env=dict(os.environ,PIP_NO_INPUT='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1')
 for name,args in [('venv',[str(provider),'-m','venv',str(envroot)]),('packages',[str(envroot/'Scripts/python.exe'),'-m','pip','install','--disable-pip-version-check','matplotlib','Pillow'])]:
  begin=time.monotonic()
  result=subprocess.run(args,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=200)
  (out/(name+'.stdout')).write_bytes(result.stdout);(out/(name+'.stderr')).write_bytes(result.stderr)
  steps.append(dict(name=name,args=args,returncode=result.returncode,seconds=time.monotonic()-begin));write(out/'steps.json',steps)
  assert result.returncode==0,(name,result.returncode)
 probe=subprocess.run([str(envroot/'Scripts/python.exe'),'-c',"import json,sys,matplotlib,PIL;matplotlib.use('Agg');import matplotlib.pyplot as p;f=p.figure();p.plot([0,1],[0,1]);p.close(f);print(json.dumps(dict(python=sys.executable,matplotlib=matplotlib.__version__,pillow=PIL.__version__,backend=matplotlib.get_backend())))"],capture_output=True,env=env,creationflags=subprocess.CREATE_NO_WINDOW,timeout=40)
 (out/'backend.stdout').write_bytes(probe.stdout);(out/'backend.stderr').write_bytes(probe.stderr);assert probe.returncode==0
 freeze=subprocess.run([str(envroot/'Scripts/python.exe'),'-m','pip','freeze','--all'],capture_output=True,env=env,creationflags=subprocess.CREATE_NO_WINDOW,timeout=40);assert freeze.returncode==0;(out/'requirements-observed.txt').write_bytes(freeze.stdout)
 result=dict(kind='timelearner_isolated_report_environment',schema_version=1,environment=str(envroot),backend=json.loads(probe.stdout),steps=steps,ready=True,scientific_model_execution=False)
 write(out/'terminal.json',result);print(json.dumps(result))
except BaseException as error:
 write(out/'exception.json',dict(type=type(error).__name__,reason=str(error),traceback=traceback.format_exc(),steps=steps));raise
