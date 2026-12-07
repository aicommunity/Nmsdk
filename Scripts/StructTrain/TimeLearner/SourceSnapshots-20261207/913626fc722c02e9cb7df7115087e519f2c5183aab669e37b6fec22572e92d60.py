from pathlib import Path
import os,sys,subprocess,json,traceback,time
base=Path('/home/user/timelearner-refactor');out=base/'readbacks/s03-native-characterization-normal-a2';out.mkdir(exist_ok=False)
sdk=base/'source-initial-threshold-normal-a4';build=base/'build-initial-threshold-normal-a4';runtime=base/'runtime-native-characterization-normal-a2';root='111d0b578566342a6159a50977c6bcdab9f9c647'
def write(n,v):(out/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def run(args,name):
 with (out/name).open('xb') as log:
  p=subprocess.Popen([str(a) for a in args],stdout=log,stderr=subprocess.STDOUT)
  write('owned-'+name+'.json',{'pid':p.pid,'start_ticks':Path('/proc',str(p.pid),'stat').read_text().rsplit(') ',1)[1].split()[19]})
  assert p.wait()==0,(name,p.returncode)
def git(*a):return subprocess.check_output(['git','-C',str(sdk),*a],text=True).strip()
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':Path('/proc',str(os.getpid()),'stat').read_text().rsplit(') ',1)[1].split()[19]});(out/'producer.py').write_bytes(Path(__file__).read_bytes())
try:
 assert not runtime.exists() and git('status','--porcelain','--untracked-files=no').strip() in ('', 'M Rdk')
 # Only examine actual cwd/exe/maps, never a command-line text match.
 users=[]
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit() or int(proc.name)==os.getpid():continue
  try:
   refs=[str((proc/'cwd').resolve()),str((proc/'exe').resolve())]
   refs+=(proc/'maps').read_text().splitlines()
   if any(str(sdk) in s or str(build) in s for s in refs):users.append(proc.name)
  except (FileNotFoundError,PermissionError,ProcessLookupError):pass
 assert not users,users
 write('closed-source-lease.json',{'active_users':users,'initial_head':git('rev-parse','HEAD')})
 run(['git','-C',sdk,'fetch','--no-recurse-submodules',base/'git-relay-threshold-archive-normal-a2.git',root],'fetch.log')
 run(['git','-C',sdk,'checkout','--detach',root],'checkout.log')
 # Rdk accepted 10e9 differs from the already built 0e70 only in docs/history.
 actual_rdk=git('-C',str(sdk/'Rdk'),'rev-parse','HEAD')
 assert actual_rdk=='0e70cf07ddc52f6af81ac0b291e299434925319c'
 write('actual-closure.json',{'root':root,'pulselib':git('-C',str(sdk/'Libraries/Nmsdk-PulseLib'),'rev-parse','HEAD'),'rdk':actual_rdk,'recorded_rdk':'10e9d05aa658dd2203c89bc84ba9166595b50014','rdk_recorded_gitlink_mismatch':True,'rdk_core_tree':git('-C',str(sdk/'Rdk'),'rev-parse','HEAD:Core')})
 run(['cmake','-S',sdk,'-B',build,'-DNMSDK_DEPLOY_ROOT='+str(runtime)],'configure.log')
 run(['cmake','--build',build,'--target','NeuroModelerConsole','--parallel','1'],'build.log')
 (out/'CMakeCache.txt').write_bytes((build/'CMakeCache.txt').read_bytes())
 sys.path.insert(0,str(sdk));os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['ASAN_OPTIONS']='detect_leaks=0'
 for k in ['LD_LIBRARY_PATH','QT_PLUGIN_PATH']:os.environ.pop(k,None)
 from Scripts.StructTrain.TimeLearner.runtime import snapshot
 write('runtime.json',snapshot(sdk,runtime/'NeuroModelerConsole',runtime/'NeuroModelerConsole.ini',build/'CMakeCache.txt'))
 write('terminal.json',{'status':'built','root':root,'model_experiments_run':False})
except BaseException as e:
 write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});write('terminal.json',{'status':'not_accepted','root':root})
print('CLOSED',flush=True)
