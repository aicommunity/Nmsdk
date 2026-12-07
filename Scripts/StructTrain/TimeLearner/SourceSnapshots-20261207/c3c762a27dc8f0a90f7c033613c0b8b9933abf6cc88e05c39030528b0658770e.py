
import pathlib,subprocess,json,os,time,traceback,shutil
base=pathlib.Path('/media/user/Data/TimeLearnerRefactor');old=base/'source-n1-measured-refinement-asan-a1';source=base/'source-finite-ranking-asan-a1';build=base/'build-finite-ranking-asan-a1';runtime=base/'runtime-s07-finite-ranking-asan-a1';out=base/'readbacks/s07-finite-ranking-build-asan-a1'
out.mkdir(exist_ok=False);start=time.monotonic();root='2f612d3247d20e9664826e3e0fe7f41886cb7ab4'
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
def run(args,name,timeout=300):
 with (out/name).open('xb') as log:subprocess.run(list(map(str,args)),stdout=log,stderr=subprocess.STDOUT,check=True,timeout=timeout)
def closure():return {n:git(old/n,'rev-parse','HEAD') for n in ('.','Libraries/Nmsdk-PulseLib','Bin','Rdk')}
write('owned-builder.json',{'pid':os.getpid(),'start_ticks':pathlib.Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],'source':str(source),'build':str(build),'root':root})
try:
 assert shutil.disk_usage(base).free>30*1024**3
 memory=dict(line.split(':',1) for line in pathlib.Path('/proc/meminfo').read_text().splitlines());assert int(memory['MemAvailable'].split()[0])>6*1024**2
 assert not source.exists() and not build.exists() and not runtime.exists()
 previous=closure();write('preserved_active_source_before.json',previous)
 run(['git','-C',old,'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git',root],'fetch-root.log')
 run(['git','-C',old,'-c','submodule.recurse=false','worktree','add','--no-checkout','--detach',source,root],'worktree-root.log')
 run(['git','-C',source,'sparse-checkout','set','--no-cone','/*','!/Reports/'],'sparse-root.log')
 run(['git','-C',source,'-c','submodule.recurse=false','checkout','--detach',root],'checkout-root.log')
 children={'Libraries/Nmsdk-PulseLib':'Nmsdk-PulseLib','Bin':'Nmsdk-Bin','Rdk':'Rdk'}
 for name,project in children.items():
  repository=old/name;wanted=git(source,'rev-parse','HEAD:'+name)
  assert pathlib.Path(git(repository,'rev-parse','--show-toplevel')).resolve()==repository.resolve()
  run(['git','-C',repository,'fetch','--no-recurse-submodules','https://github.com/aicommunity/'+project+'.git',wanted],'fetch-'+project+'.log')
  run(['git','-C',repository,'-c','submodule.recurse=false','worktree','add','--detach',source/name,wanted],'worktree-'+project+'.log')
 assert closure()==previous;write('preserved_active_source_after.json',closure())
 cache={}
 for line in (base/'build-n1-measured-refinement-asan-a1/CMakeCache.txt').read_text().splitlines():
  if line and not line.startswith(('#','//')) and '=' in line:
   k,v=line.split('=',1);cache[k.split(':',1)[0]]=v
 names=['CMAKE_BUILD_TYPE','CMAKE_CXX_FLAGS_RELWITHDEBINFO','CMAKE_C_FLAGS_RELWITHDEBINFO','CMAKE_EXE_LINKER_FLAGS','NMSDK_ENABLE_INTERACTIVE_GUI_TESTS','RDK_BUILD_LEGACY_ENGINE_UNIT_TESTS']+[n for n in cache if n.startswith('RDK_USE_')]
 args=['cmake','-S',source,'-B',build,'-DNMSDK_DEPLOY_ROOT='+str(runtime),'-DNMSDK_RESOURCE_ROOT='+str(source/'Bin'),'-DNMSDK_BUILD_PARALLEL_JOBS=2','-DBUILD_TESTING=ON']+['-D'+n+'='+cache[n] for n in names]
 write('configure_request.json',{'arguments':list(map(str,args)),'parallel_jobs':2})
 run(args,'configure.log',600);run(['cmake','--build',build,'--target','Test_PulseLib_StorageComponents','NeuroModelerConsole','--parallel','2'],'build.log',21600)
 write('terminal.json',{'execution':'completed','root':root,'runtime':str(runtime),'elapsed_wall_seconds':time.monotonic()-start});print('BUILD_COMPLETED',flush=True)
except BaseException as e:
 write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});raise
