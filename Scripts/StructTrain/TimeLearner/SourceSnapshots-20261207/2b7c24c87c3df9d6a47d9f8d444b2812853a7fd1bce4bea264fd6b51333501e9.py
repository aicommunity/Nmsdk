from pathlib import Path
import sys,os,subprocess,json,traceback,datetime,pip
b=Path('/home/user/Nmsdk-tools/plot-runtime-fr4');b.mkdir(parents=True,exist_ok=False)
def write(name,value):
 with(b/name).open('x',encoding='utf-8')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
try:
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 for phase,args,timeout in [('venv',[sys.executable,'-B','-m','venv','--without-pip',str(b/'venv')],120),('install',[str(b/'venv/bin/python'),'-B','-m','pip','install','--disable-pip-version-check','--ignore-installed','--only-binary=:all:','--retries','1','--timeout','20','matplotlib==3.9.4','pip=='+pip.__version__],900)]:
  with(b/(phase+'.stdout.log')).open('xb')as stdout,(b/(phase+'.stderr.log')).open('xb')as stderr:r=subprocess.run(args,stdout=stdout,stderr=stderr,timeout=timeout,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',**({'PYTHONPATH':str(Path(pip.__file__).resolve().parent.parent)}if phase=='install'else{})))
  write(phase+'-result.json',dict(arguments=args,returncode=r.returncode));assert r.returncode==0,phase+'_failed'
 r=subprocess.run([str(b/'venv/bin/python'),'-B','-m','pip','freeze','--all'],capture_output=True,text=True,check=True);(b/'requirements.lock.txt').write_text(r.stdout);code='import matplotlib,sys,json,numpy;print(json.dumps(dict(python=sys.version,matplotlib=matplotlib.__version__,numpy=numpy.__version__)))';r=subprocess.run([str(b/'venv/bin/python'),'-B','-c',code],capture_output=True,text=True,check=True);env=json.loads(r.stdout);assert env['matplotlib']=='3.9.4';write('terminal.json',dict(execution='completed',environment=env,source_tree='/home/user/Nmsdk',source_tree_modified=False,scientific_experiment_started=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));print(json.dumps(env))
except BaseException as e:write('failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
