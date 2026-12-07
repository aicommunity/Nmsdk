from pathlib import Path
import os,json,hashlib,subprocess,sys,traceback,venv
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2);f.write('\n')
def run(n,args,seconds,env=None):
 with(out/(n+'-stdout.log')).open('xb')as stdout,(out/(n+'-stderr.log')).open('xb')as stderr:r=subprocess.run(args,stdout=stdout,stderr=stderr,timeout=seconds,env=env)
 write(out/(n+'-closed.json'),dict(returncode=r.returncode));assert not r.returncode,n+'_failed'
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert json.loads((nas/'archive.root.json').read_bytes())['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';wheels=nas/'operations/timelearner/renderer-linux310-fr1081-wheels';assert not wheels.exists();wheels.mkdir();env=Path(q['venv']);assert not env.exists();venv.EnvBuilder(with_pip=False,symlinks=False).create(env);site=env/'lib/python3.10/site-packages';assert site.is_dir()
 run('download',[sys.executable,'-B','-m','pip','--isolated','download','--only-binary=:all:','--no-cache-dir','--dest',str(wheels),'matplotlib==3.10.9'],1200)
 rows={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in wheels.iterdir()if p.is_file()};write(out/'downloaded-wheels.json',rows);write(wheels/'manifest.json',dict(kind='timelearner_plot_renderer_wheels',schema_version=1,python=sys.version,files=rows,model_data=False,SDK_unchanged=True))
 run('install',[sys.executable,'-B','-m','pip','--isolated','install','--no-index','--find-links',str(wheels),'--only-binary=:all:','--no-compile','--target',str(site),'matplotlib==3.10.9'],600)
 run('probe',[str(env/'bin/python'),'-B','-c',"import sys,json,matplotlib;matplotlib.use('Agg');from matplotlib import pyplot;assert matplotlib.__version__=='3.10.9';print(json.dumps(dict(python=sys.executable,version=matplotlib.__version__,backend=matplotlib.get_backend())))"],120,dict(os.environ,MPLCONFIGDIR=str(out/'mpl-cache')))
 records={}
 for p in env.rglob('*'):
  if p.is_file():
   with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
   records[p.relative_to(env).as_posix()]=dict(bytes=p.stat().st_size,sha256=h)
 write(out/'environment-files.json',records);write(out/'terminal.json',dict(execution='completed',validity='valid',python=str(env/'bin/python'),matplotlib='3.10.9',backend='Agg',files=len(records),wheels=str(wheels),system_packages_unchanged=True,SDK_unchanged=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
