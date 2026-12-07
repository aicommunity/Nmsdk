from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,shutil,time,signal
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,resolved_libraries

def load(p):return json.loads(p.read_bytes())
def write(p,z):p.write_bytes((json.dumps(z,indent=2,allow_nan=False)+'\n').encode())
def run(label,args):
 write(out/(label+'-command.json'),dict(argv=args,cwd=str(out)));stream=(out/(label+'.log')).open('xb');p=subprocess.Popen(args,cwd=out,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True);start=time.monotonic();ticks=Path('/proc',str(p.pid),'stat').read_text().rsplit(')',1)[1].split()[19];write(out/(label+'-owner.json'),dict(pid=p.pid,start_ticks=ticks,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 try:
  while p.poll()is None:
   if shutil.disk_usage(out).free<36*1024**3 or time.monotonic()-start>14400:raise RuntimeError('owned_build_disk_or_wall_budget')
   time.sleep(5)
  assert p.returncode==0,(label,p.returncode)
 except BaseException:
  if p.poll()is None:
   assert Path('/proc',str(p.pid),'stat').read_text().rsplit(')',1)[1].split()[19]==ticks;os.killpg(p.pid,signal.SIGTERM)
   try:p.wait(timeout=20)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=10)
  raise
 finally:stream.close()
 write(out/(label+'-result.json'),dict(returncode=p.returncode,wall_seconds=time.monotonic()-start))
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));previous=Path('/home/user/Nmsdk-builds/native-recorded-inputs-fr741');assert(previous/'failure.json').is_file()and not(previous/'build-owner.json').exists();closure=source_closure(source);assert closure==load(previous/'source-before.json')and closure['root']['head']==q['source_commit'];write(out/'source-before.json',closure);assert shutil.disk_usage(out).free>64*1024**3
 cache=Path('/home/user/Nmsdk-builds/native-image-rest-diagnostic-fr220/build/CMakeCache.txt');values={};types={}
 for l in cache.read_text().splitlines():
  if l and not l.startswith(('#','//'))and'='in l and':'in l.split('=',1)[0]:a,v=l.split('=',1);k,t=a.split(':',1);values[k]=v;types[k]=t
 keys=['CMAKE_COMMAND','CMAKE_MAKE_PROGRAM','CMAKE_CXX_COMPILER','NMSDK_REAL_MAKE_PROGRAM','Qt6_DIR']
 for k in keys:assert Path(values[k]).exists(),(k,values[k])
 features={k:v for k,v in values.items()if types[k]=='BOOL'and(k.startswith('RDK_')or k=='NO_MOTION_CONTROL')};assert features['RDK_LLM_BUILD_EMBEDDED']=='OFF';write(out/'toolchain.json',dict(cache=file_record(cache),selected_values={k:values[k]for k in keys},tools={k:file_record(Path(values[k]))for k in keys if k!='Qt6_DIR'},explicit_features_copied_from_verified_cache=features,previous_failed_configure=file_record(previous/'configure.log')))
 build=out/'build';runtime=out/'runtime';jobs=max(1,min(2,(os.cpu_count()or 2)-2));args=[values['CMAKE_COMMAND'],'-S',str(source),'-B',str(build),'-G','Unix Makefiles','-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON','-DNMSDK_BUILD_PARALLEL_JOBS='+str(jobs),'-DNMSDK_BUILD_RECORDED_MODEL_INPUT_TESTS=ON','-DCMAKE_CXX_COMPILER='+values['CMAKE_CXX_COMPILER'],'-DCMAKE_MAKE_PROGRAM='+values['CMAKE_MAKE_PROGRAM'],'-DNMSDK_REAL_MAKE_PROGRAM='+values['NMSDK_REAL_MAKE_PROGRAM'],'-DQT_MAJOR=6','-DQt6_DIR='+values['Qt6_DIR'],'-DNMSDK_DEPLOY_ROOT='+str(runtime)]+['-D'+k+'='+v for k,v in sorted(features.items())]
 google=cache.parent/'_deps/googletest-src'
 if(google/'CMakeLists.txt').is_file():args.append('-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST='+str(google));write(out/'googletest-source.json',file_record(google/'CMakeLists.txt'))
 run('configure',args);run('build',[values['CMAKE_COMMAND'],'--build',str(build),'--target','Test_PulseLib_StorageComponents','--parallel',str(jobs)]);assert source_closure(source)==closure;write(out/'source-after.json',closure);exe=runtime/'Test_PulseLib_StorageComponents';assert exe.is_file();write(out/'built-executable.json',dict(executable=file_record(exe),resolved_libraries=resolved_libraries(exe)));write(out/'terminal.json',dict(execution='completed',validity='valid',source=str(source),root_commit=q['source_commit'],compile_jobs=jobs,isolated_runtime=str(runtime),Cxx_tests_run=False,recorded_inputs_still_require_separate_owned_gate=True,prior_failures_preserved=True,whole_stage_accepted=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
