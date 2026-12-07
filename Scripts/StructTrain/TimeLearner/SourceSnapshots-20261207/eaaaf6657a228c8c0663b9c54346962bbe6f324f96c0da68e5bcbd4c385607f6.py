
import pathlib,subprocess,json,os,time,traceback
base=pathlib.Path('/media/user/Data/TimeLearnerRefactor');old=base/'source-n1-measured-refinement-asan-a1';source=base/'source-finite-ranking-asan-a1';build=base/'build-finite-ranking-asan-a1';runtime=base/'runtime-s07-finite-ranking-asan-a2';out=base/'readbacks/s07-finite-ranking-build-asan-a2';out.mkdir(exist_ok=False);start=time.monotonic();root='fbe7b667faaeb5eb17319d9d3a4a5b8d92c86754'
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
def run(args,name,timeout=300):
 with (out/name).open('xb') as log:subprocess.run(list(map(str,args)),stdout=log,stderr=subprocess.STDOUT,check=True,timeout=timeout)
write('owned-builder.json',{'pid':os.getpid(),'start_ticks':pathlib.Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],'source':str(source),'build':str(build),'root':root})
try:
 prior=base/'readbacks/s07-finite-ranking-build-asan-a1';assert (prior/'exception.json').is_file()
 o=json.loads((prior/'owned-builder.json').read_text());p=pathlib.Path('/proc',str(o['pid']));assert not p.exists() or (p/'stat').read_text().rsplit(') ',1)[1].split()[0]=='Z'
 users=[]
 for p in pathlib.Path('/proc').iterdir():
  if not p.name.isdigit() or p.name==str(os.getpid()):continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   paths=[(p/'cwd').resolve(),(p/'exe').resolve()]
   paths.extend(pathlib.Path(l.split()[-1]) for l in (p/'maps').read_text().splitlines() if '/' in l)
   if any(q==source or source in q.parents or q==build or build in q.parents for q in paths):users.append(p.name)
  except (FileNotFoundError,ProcessLookupError):pass
  except PermissionError:
   comm=(p/'comm').read_text().strip()
   assert comm in ('(sd-pam)','ssh-agent','sshd'),('unknown_same_uid_process_access',p.name,comm)
 write('process-guard.json',{'users':users});assert not users
 assert not runtime.exists()
 child_rows=git(old,'config','-f','.gitmodules','--get-regexp','submodule.*.path').splitlines()
 paths=[row.split(' ',1)[1] for row in child_rows]
 preserved={n:git(old/n,'rev-parse','HEAD') for n in ['.']+paths}
 write('preserved_active_source_before.json',preserved)
 assert not git(source,'status','--porcelain','--untracked-files=no')
 run(['git','-C',source,'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git',root],'fetch-root.log')
 run(['git','-C',source,'-c','submodule.recurse=false','checkout','--detach',root],'checkout-root.log')
 for index,name in enumerate(paths):
  wanted=git(source,'rev-parse','HEAD:'+name);destination=source/name;repository=old/name
  assert pathlib.Path(git(repository,'rev-parse','--show-toplevel')).resolve()==repository.resolve()
  url=git(source,'config','-f','.gitmodules','--get','submodule.'+name+'.url')
  assert url.startswith('git@github.com:aicommunity/');url=url.replace('git@github.com:','https://github.com/',1)
  run(['git','-C',repository,'fetch','--no-recurse-submodules',url,wanted],'fetch-child-'+str(index)+'.log')
  if (destination/'.git').exists():
   assert not git(destination,'status','--porcelain','--untracked-files=no')
   if git(destination,'rev-parse','HEAD')!=wanted:run(['git','-C',destination,'-c','submodule.recurse=false','checkout','--detach',wanted],'checkout-child-'+str(index)+'.log')
  else:run(['git','-C',repository,'-c','submodule.recurse=false','worktree','add','--detach',destination,wanted],'worktree-child-'+str(index)+'.log')
 assert {n:git(old/n,'rev-parse','HEAD') for n in preserved}==preserved
 write('preserved_active_source_after.json',preserved)
 write('source-closure.json',{n:git(source/n,'rev-parse','HEAD') for n in preserved})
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
