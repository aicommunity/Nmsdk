from pathlib import Path
import hashlib,json,os,signal,subprocess,sys,time,traceback
sys.dont_write_bytecode=True
q=json.loads(Path(sys.argv[1]).read_bytes());b=Path('/home/user/Nmsdk-experiments')
c=b/'requests'/q['job_id'];out=b/'readbacks'/q['job_id']
assert q['kind']=='timelearner_isolated_plotting_environment' and q['schema_version']==1
assert Path(sys.argv[1]).resolve(strict=True)==c/'request.json' and not out.exists()
assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service' and (group/'memory.max').read_text().strip()==str(1024**3)
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in
 [(Path(q['actor']),'read'),(c,'read'),(out,'write')]],ttl_seconds=1800,
 demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=2*1024**3))
def write(path,value):
 with Path(path).open('x',encoding='utf8')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
out.mkdir();(out/'tmp').mkdir();(out/'wheels').mkdir()
write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
 unit=q['unit'],control_group=str(group),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
write(out/'reservation.json',lease);before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'source-before.json',before)
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(out/'tmp'),MPLCONFIGDIR=str(out/'matplotlib-config'),
 OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
def command(label,args):
 write(out/(label+'-command.json'),args)
 with(out/(label+'.log')).open('xb')as log:
  subprocess.run(args,cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1200)
 assert _allocated_output_bytes(out)<=2*1024**3
try:
 # Keep all wheels and exact hashes. The system/user site is not modified.
 command('download',['/usr/bin/python3','-B','-m','pip','--isolated','--disable-pip-version-check',
  'download','--only-binary=:all:','--no-cache-dir','--dest',str(out/'wheels'),'matplotlib'])
 wheels={p.name:file_record(p)for p in(out/'wheels').glob('*.whl')};assert wheels
 write(out/'wheel-records.json',wheels)
 command('install',['/usr/bin/python3','-B','-m','pip','--isolated','--disable-pip-version-check',
  'install','--no-index','--find-links',str(out/'wheels'),'--no-cache-dir','--target',str(out/'site-packages'),'matplotlib'])
 code="import sys,json;sys.dont_write_bytecode=True;sys.path[:0]="+repr([str(out/'site-packages'),q['actor']])+";from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime;print(json.dumps(plotting_runtime()))"
 command('Agg-validation',['/usr/bin/python3','-B','-c',code])
 command('installed-versions',['/usr/bin/python3','-B','-m','pip','--isolated','list','--path',str(out/'site-packages'),'--format=json'])
 after=_source_snapshot(Path(q['actor']),q['actor_commit']);assert after==before
 write(out/'source-after.json',after)
 write(out/'terminal.json',dict(execution='completed',validity='isolated_Agg_environment_ready',
  site_packages=str(out/'site-packages'),wheel_files=len(wheels),wheel_records=file_record(out/'wheel-records.json'),
  Agg_validation=file_record(out/'Agg-validation.log'),system_python_unchanged=True,source_unchanged=True,
  new_model_calls=0,figures_rendered=False,scientific_verdict=None))
except BaseException as error:
 write(out/'failure.json',dict(reason=str(error),traceback=traceback.format_exc(),new_model_calls=0));raise
finally:
 members=lambda:[int(v)for v in(group/'cgroup.procs').read_text().split()if int(v)!=os.getpid()]
 for sig in(signal.SIGTERM,signal.SIGKILL):
  for pid in members():
   try:os.kill(pid,sig)
   except ProcessLookupError:pass
  if members():time.sleep(2)
 assert not members()
 registry.release(lease['token'],note='Own dependency preparation and all installer children closed; no scientific model execution.')
