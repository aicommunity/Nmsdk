from pathlib import Path
import os,json,subprocess,hashlib,sys,traceback
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2);f.write('\n')
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  while True:
   b=f.read(1024**2)
   if not b:break
   h.update(b)
 return h.hexdigest()
def inventory(root):return {p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=digest(p))for p in root.rglob('*')if p.is_file()}
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));prior=Path(q['prior']);error=json.loads((prior/'failure.json').read_bytes());assert error['error']=="module 'hashlib' has no attribute 'file_digest'";assert all(json.loads((prior/(n+'-closed.json')).read_bytes())['returncode']==0 for n in ['download','install','probe']);write(out/'original-failure.json',error)
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert json.loads((nas/'archive.root.json').read_bytes())['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';wheels=nas/'operations/timelearner/renderer-linux310-fr1081-wheels';m=json.loads((wheels/'manifest.json').read_bytes());assert m['kind']=='timelearner_plot_renderer_wheels';assert set(p.name for p in wheels.iterdir())==set(m['files'])|{'manifest.json'}
 for n,r in m['files'].items():assert((wheels/n).stat().st_size,digest(wheels/n))==(r['bytes'],r['sha256'])
 env=Path(q['venv']);before=inventory(env);write(out/'environment-before.json',before)
 with(out/'probe-stdout.log').open('xb')as stdout,(out/'probe-stderr.log').open('xb')as stderr:r=subprocess.run([str(env/'bin/python'),'-B','-c',"import sys,json,matplotlib;matplotlib.use('Agg');from matplotlib import pyplot;assert matplotlib.__version__=='3.10.9';print(json.dumps(dict(python=sys.executable,version=matplotlib.__version__,backend=matplotlib.get_backend())))"],stdout=stdout,stderr=stderr,timeout=120,env=dict(os.environ,MPLCONFIGDIR=str(out/'mpl-cache')))
 assert not r.returncode;assert inventory(env)==before;write(out/'environment-after.json',before);write(out/'terminal.json',dict(execution='completed',validity='valid',python=str(env/'bin/python'),matplotlib='3.10.9',backend='Agg',files=len(before),wheels_manifest_sha256=digest(wheels/'manifest.json'),environment_unchanged=True,no_reinstallation=True,original_setup_failure_preserved=True,system_packages_and_SDK_unchanged=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
