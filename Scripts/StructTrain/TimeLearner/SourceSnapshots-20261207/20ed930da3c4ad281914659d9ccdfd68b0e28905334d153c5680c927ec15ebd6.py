import pathlib,subprocess,json,os,time,traceback
base=pathlib.Path('/home/user/timelearner-refactor');source=base/'source-n1-measured-refinement-normal-a1';build=base/'build-n1-measured-refinement-normal-a1';out=base/'readbacks/s07-finite-ranking-physics-build-normal-a1';out.mkdir(exist_ok=False);runtime=base/'runtime-s07-finite-ranking-physics-normal-a1';assert not runtime.exists()
def write(n,v):
 with (out/n).open('x') as f:json.dump(v,f,indent=2);f.write('\n')
write('owned-builder.json',{'pid':os.getpid(),'start_ticks':pathlib.Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],'source':str(source),'build':str(build),'root':'5b2773a2d9c96a55bc9f563bc7a485d7ee8f38ad'})
def run(args,name,timeout=300):
 with (out/name).open('xb') as log:r=subprocess.run(list(map(str,args)),stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
 if r.returncode:raise RuntimeError(name+':'+str(r.returncode))
def git(*args):return subprocess.check_output(['git','-C',str(source),*args],text=True).strip()
try:
 old=base/'readbacks/s07-finite-ranking-physics-baseline-normal-a1';o=json.loads((old/'owned-cli.json').read_text());assert not pathlib.Path('/proc',str(o['pid'])).exists();assert len(json.loads((old/'result/result.json').read_text())['inventory']['failed_test_ids'])==4
 publication=json.loads((base/'readbacks/s07-finite-ranking-physics-baseline-publication-normal-a1/publication.json').read_text());assert publication['commit']=='d6fb8ce3da25582afd25a544d4d669cd39dfc3fe'
 ancestors={};pid=os.getpid()
 while pid>1:
  fields=pathlib.Path('/proc',str(pid),'stat').read_text().rsplit(') ',1)[1].split();ancestors[str(pid)]=fields[19];pid=int(fields[1])
 users=[];excluded=[];roots=[source.resolve(),build.resolve()]
 for p in pathlib.Path('/proc').iterdir():
  if not p.name.isdigit() or p.name==str(os.getpid()):continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   paths=[(p/'cwd').resolve(strict=True),(p/'exe').resolve(strict=True)];paths.extend(pathlib.Path(l.split()[-1]) for l in (p/'maps').read_text().splitlines() if '/' in l)
   for fd in (p/'fd').iterdir():
    try:paths.append(fd.resolve(strict=True))
    except FileNotFoundError:pass
   if any(any(q==r or r in q.parents for r in roots) for q in paths):users.append(p.name)
  except (FileNotFoundError,ProcessLookupError):pass
  except PermissionError:
   comm=(p/'comm').read_text().strip();cmd=(p/'cmdline').read_bytes().replace(b'\0',b' ').strip()
   if ((comm=='(sd-pam)' and cmd==b'(sd-pam)') or (comm=='ssh-agent' and (cmd.startswith(b'/usr/bin/ssh-agent ') or cmd==b'ssh-agent -s')) or (comm=='sshd' and p.name in ancestors and (p/'stat').read_text().rsplit(') ',1)[1].split()[19]==ancestors[p.name])):excluded.append({'pid':p.name,'comm':comm});continue
   raise RuntimeError('unknown_same_uid_process_access:'+p.name+':'+comm)
 write('process-guard.json',{'users':users,'excluded_noncomputing':excluded});assert not users,users
 assert not git('status','--porcelain','--untracked-files=no')
 run(['git','-C',source,'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git','5b2773a2d9c96a55bc9f563bc7a485d7ee8f38ad'],'fetch.log')
 run(['git','-C',source,'-c','submodule.recurse=false','checkout','--detach','5b2773a2d9c96a55bc9f563bc7a485d7ee8f38ad'],'checkout.log')
 for name in ('Libraries/Nmsdk-PulseLib','Bin','Rdk'):
  repo=source/name;actual=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();wanted=git('rev-parse','HEAD:'+name)
  assert not subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--untracked-files=no'],text=True).strip()
  if actual!=wanted:
   project={'Libraries/Nmsdk-PulseLib':'Nmsdk-PulseLib','Bin':'Nmsdk-Bin','Rdk':'Rdk'}[name]
   run(['git','-C',repo,'fetch','--no-recurse-submodules','https://github.com/aicommunity/'+project+'.git',wanted],'fetch-'+project+'.log')
   assert subprocess.check_output(['git','-C',str(repo),'rev-parse','FETCH_HEAD'],text=True).strip()==wanted
   run(['git','-C',repo,'-c','submodule.recurse=false','checkout','--detach',wanted],'checkout-'+project+'.log')
 run(['cmake','-S',source,'-B',build,'-DNMSDK_DEPLOY_ROOT='+str(runtime)],'configure.log')
 args=['cmake','--build',str(build),'--target','Test_PulseLib_StorageComponents','NeuroModelerConsole','--parallel','2'];write('request.json',{'arguments':args,'wall_seconds':7200});run(args,'build.log',7200)
 write('terminal.json',{'execution':'completed','root':git('rev-parse','HEAD'),'runtime':str(runtime)});print('BUILD_COMPLETED',flush=True)
except BaseException as e:
 write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});print('BUILD_FAILED',str(e),flush=True);raise
