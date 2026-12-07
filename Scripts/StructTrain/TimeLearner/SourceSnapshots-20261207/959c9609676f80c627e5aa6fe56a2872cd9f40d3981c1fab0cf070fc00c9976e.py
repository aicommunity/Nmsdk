from pathlib import Path
import os,sys,json,time,subprocess,shutil,traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=c/'state';out.mkdir()
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
def alive(z):
 try:return Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(z['start_ticks'])
 except OSError:return False
def groups():
 result=[]
 for name in ['search','lifecycle','recognition','legacy-negative']:
  directory=Path(q['build_output'])/name/'process/contained'
  if(directory/'owned-unit.json').is_file():
   binding=load(directory/'owned-unit.json');request=load(directory/'request.json')
   assert request['controller']=={k:q['owner'][k]for k in ['pid','start_ticks']}
   assert request['runtime_fingerprint']==q['runtime_fingerprint']
   result.append((directory,binding))
 return result
def members(binding):
 p=Path('/sys/fs/cgroup')/binding['control_group'].lstrip('/');assert p.is_relative_to('/sys/fs/cgroup/user.slice')
 if not p.exists():return False
 for f in p.rglob('cgroup.procs'):
  try:
   if f.read_text().strip():return True
  except FileNotFoundError:pass
 return False
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));begun=time.monotonic()
 while True:
  free=shutil.disk_usage('/').free;current=groups()
  if free<q['stop_before_free_bytes']:
   root=Path(q['source']);assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()==q['source_commit'];sys.path.insert(0,str(root))
   from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
   stopped=[]
   for directory,binding in current:
    if not inspect(directory)['all_processes_closed']:stop(directory);stopped.append(str(directory))
   if alive(q['owner']):subprocess.run(['systemctl','--user','stop',q['build_unit']],check=True,capture_output=True)
   write(out/'terminal.json',dict(execution='stopped_on_disk_floor',free_bytes=free,minimum_free_bytes=q['minimum_free_bytes'],stopped_owned_native_groups=stopped,scientific_verdict=None));break
  if not alive(q['owner'])and not any(members(binding)for directory,binding in current):
   write(out/'terminal.json',dict(execution='completed',reason='declared_builder_identity_absent_and_all_declared_native_groups_closed',free_bytes=free,scientific_verdict=None));break
  assert time.monotonic()-begun<39000;time.sleep(10)
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
