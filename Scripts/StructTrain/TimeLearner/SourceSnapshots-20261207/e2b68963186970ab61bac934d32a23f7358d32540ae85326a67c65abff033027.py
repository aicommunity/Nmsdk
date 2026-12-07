from pathlib import Path
import os,sys,json,subprocess,hashlib,time,traceback,shutil,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A=Path(q['base']),Path(q['actor'])
O=B/'readbacks'/q['job_id'];W=B/'validation-sources'/q['job_id'];assert not O.exists() and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
def write(name,value):return write_json_record(O/name,value,output_root=O)
def require(value,reason):
 if not value:raise ValueError(reason)
pool=lease=None;begun=time.monotonic()
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().split('0::',1)[1].strip().lstrip('/')
def members():return [int(x) for x in (group/'cgroup.procs').read_text().split()]
def guard():
 require(time.monotonic()-begun<1200 and not (C/'cancel.request').exists(),'component_wall_or_cancel')
 require(shutil.disk_usage(B).free>=int(1.5*1024**3),'component_Elder_disk_floor')
 require(_allocated_output_bytes(O)+_allocated_output_bytes(W)<=64*1024**2,'component_output_bound')
 if lease:pool.heartbeat(lease['token'],ttl_seconds=1200)
def dependency():
 d=json.loads((C/'dependency.json').read_bytes());root=Path(d['root']);actual={}
 for base,dirs,names in os.walk(root):
  dirs[:]=[p for p in dirs if p!='.git']
  for name in names:
   p=Path(base)/name;require(not p.is_symlink(),'component_dependency_symlink');raw=p.read_bytes();actual[p.relative_to(root).as_posix()]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 require(actual==d['files'],'component_dependency_changed')
 return d
def command(label,args,env=None):
 guard();started=time.monotonic()
 with (O/(label+'-stdout.log')).open('xb') as out,(O/(label+'-stderr.log')).open('xb') as err:
  p=subprocess.Popen(args,cwd=W,stdout=out,stderr=err,stdin=subprocess.DEVNULL,env=env)
  try:
   while p.poll() is None:guard();time.sleep(.4)
  except BaseException:
   p.terminate()
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:p.kill();p.wait(timeout=3)
   raise
 write(label+'.json',dict(arguments=args,returncode=p.returncode,wall_seconds=time.monotonic()-started,stdout=file_record(O/(label+'-stdout.log')),stderr=file_record(O/(label+'-stderr.log'))))
 require(p.returncode==0,'component_command_failed:'+label)
 require(set(members())=={os.getpid()},'component_command_descendants_remaining:'+label)
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'component_worker_changed')
 before=_source_snapshot(A,q['actor_commit']);dep=dependency();guard()
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(Path(dep['root']),'read'),(O,'write'),(W,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1536*1024**2,disk_bytes=64*1024**2))
 write('reservations.json',lease);write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 write('limits.json',dict(cgroup=str(group),memory_max=(group/'memory.max').read_text().strip(),swap_max=(group/'memory.swap.max').read_text().strip(),pids_max=(group/'pids.max').read_text().strip(),source_GTest_Git_integrity_attested=False))
 restored=[]
 for name,destination in [('root','source'),('PulseLib','source/Libraries/Nmsdk-PulseLib'),('Rdk','source/Rdk')]:
  projection=json.loads((C/(name+'-projection.json')).read_bytes());r=restore_repository(W/destination,projection,C);restored.append(dict(repository=name,**r));guard()
 source=W/'source';build=W/'build'
 write('source-restoration.json',dict(projections=restored,dependency_namespace_sha256=dep['namespace_sha256'],dependency_source_bytes=dep['source_bytes'],full_SDK_attested=False))
 for path in ('Scripts/audit-probes/generate_probes.py','Scripts/audit-probes/review-20260924/generate_analyzer_probe.py'):
  require(not (source/path).exists(),'component_retired_source_present')
 command('configure',['/usr/bin/cmake','-S',str(source/'Scripts/audit-probes'),'-B',str(build),'-G','Unix Makefiles','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_COMPILER=/usr/bin/c++','-DCMAKE_MAKE_PROGRAM=/usr/bin/make','-DGTEST_SOURCE='+dep['root'],'-DBUILD_GMOCK=OFF','-DINSTALL_GTEST=OFF','-DQt5_DIR=/usr/lib/x86_64-linux-gnu/cmake/Qt5'])
 command('build',['/usr/bin/cmake','--build',str(build),'--target','audit_existing_gui','audit_counterexamples','--parallel','1'])
 results=O/'gtest';results.mkdir();env={**os.environ,'GTEST_OUTPUT':'xml:'+str(results)+'/','QT_QPA_PLATFORM':'offscreen'}
 command('ctest',['/usr/bin/ctest','--test-dir',str(build),'--output-on-failure','--output-junit',str(O/'ctest.xml')],env)
 totals=dict(tests=0,failures=0,errors=0,disabled=0,skipped=0);xmls=list(results.glob('*.xml'));require(len(xmls)==2,'component_test_xml_count')
 for p in xmls:
  root=ET.parse(p).getroot()
  for key in totals:totals[key]+=int(root.attrib.get(key,0))
  totals['skipped']+=len(root.findall('.//testcase/skipped'))
 require(totals==dict(tests=16,failures=0,errors=0,disabled=0,skipped=0),'component_actual_test_counts:'+repr(totals))
 dependency();require(_source_snapshot(A,q['actor_commit'])==before,'component_actor_changed')
 for name,destination in [('root','source'),('PulseLib','source/Libraries/Nmsdk-PulseLib'),('Rdk','source/Rdk')]:
  projection=json.loads((C/(name+'-projection.json')).read_bytes())
  for path,row in projection['inventory'].items():
   if path in projection['inventory']:
    raw=(W/destination/path).read_bytes();require(len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],'component_test_source_changed')
 require(set(members())=={os.getpid()},'component_remaining_descendants')
 guard();write('terminal.json',dict(execution='completed',validity='direct_production_PostTune_GUI_tests_only',tests=totals,source_commits=q['source_commits'],source_and_dependency_unchanged=True,source_projection_scope=q['projection_scope'],extracted_method_generator_calls=0,new_Train=False,neuron_lifecycle_or_training_attested=False,primary_archive_pending=True,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if lease and set(members())=={os.getpid()}:pool.release(lease['token'],note='Direct production component CMake gate ended; all command descendants closed.')
