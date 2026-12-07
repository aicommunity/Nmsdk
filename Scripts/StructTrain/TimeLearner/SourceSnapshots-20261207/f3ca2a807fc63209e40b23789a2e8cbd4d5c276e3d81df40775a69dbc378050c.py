from pathlib import Path
import subprocess,json,time,sys,shutil,os,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);control=c/'watcher-state';control.mkdir()
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
write(control/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
unit='timelearner-lifecycle-counters-build-fr493';started=False
try:
 r=subprocess.run(['systemd-run','--user','--collect','--unit='+unit,'--property=MemoryMax=16G','--property=CPUQuota=400%','--property=TasksMax=256','--property=RuntimeMaxSec=38400','--setenv=PYTHONDONTWRITEBYTECODE=1','python3','-B',str(c/'worker.py')],capture_output=True,text=True);assert r.returncode==0,r.stderr;started=True
 begun=time.monotonic()
 while True:
  free=shutil.disk_usage('/').free
  if free<33*1024**3:
   root=Path(q['source']);groups=[out/name/'process/contained'for name in ['search','lifecycle','recognition','legacy-negative']];existing=[p for p in groups if(p/'binding.json').is_file()]
   stopped=[]
   if existing:
    assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()==q['root_commit'];sys.path.insert(0,str(root))
    from Scripts.StructTrain.TimeLearner.contained_process import stop,inspect
    for p in existing:
     observed=inspect(p)
     if not observed['all_processes_closed']:stop(p);stopped.append(str(p))
   subprocess.run(['systemctl','--user','stop',unit],check=True,capture_output=True);write(control/'floor-stop.json',dict(free_bytes=free,stop_before_bytes=33*1024**3,minimum_free_bytes=32*1024**3,owned_groups_stopped=stopped));raise RuntimeError('jump12 disk floor stopped only the declared build and native groups')
  state=subprocess.run(['systemctl','--user','show',unit,'--property=ActiveState','--value'],capture_output=True,text=True).stdout.strip()
  if state not in ['active','activating','deactivating']:
   assert(out/'terminal.json').is_file()or(out/'failure.json').is_file(),'closed build without terminal record'
   write(control/'terminal.json',dict(execution='completed',build_terminal_present=(out/'terminal.json').is_file(),build_failure_present=(out/'failure.json').is_file(),free_bytes=free));break
  assert time.monotonic()-begun<39000
  time.sleep(15)
except BaseException as e:write(control/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
