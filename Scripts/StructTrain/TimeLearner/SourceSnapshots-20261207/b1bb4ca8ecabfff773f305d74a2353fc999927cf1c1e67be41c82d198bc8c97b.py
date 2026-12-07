from pathlib import Path
import datetime,hashlib,json,os,shlex,shutil,subprocess,sys,threading,time,traceback,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);S=Path(q['sdk']);build=Path(q['component_build']);target=build/'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir';oldrt=Path(q['component_runtime']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,snapshot
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
waiting=B/'readbacks'/q['awaited_job'];waiting_since=time.monotonic()
while True:
 if(waiting/'failure.json').is_file():raise RuntimeError('preceding_rotation_failed_no_automatic_native_retry')
 if(C/'cancel.request').exists()or time.monotonic()-waiting_since>24000:raise RuntimeError('guard_fixture_wait_stopped')
 if(waiting/'terminal.json').is_file():
  assert load(waiting/'terminal.json')['execution']=='completed';owner=load(waiting/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat'
  if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']:break
 time.sleep(10)
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'AdditionalStorageProfiles.cpp')['sha256']==q['fixture_sha256']and not O.exists();assert shutil.disk_usage(B).free>=16*1024**3+96*1024**2
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(S,'read'),(build,'read'),(oldrt,'read'),(Path(q['profile_input']),'read'),(O,'write')]]),ttl_seconds=600,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=96*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);closure=source_closure(S);source_before=_source_snapshot(S,closure['root']['head']);begun=time.monotonic();stop=threading.Event();errors=[];lock=threading.Lock()

def guard(state=None):
 if errors:raise RuntimeError('fixture_watchdog_failed:'+repr(errors))
 if time.monotonic()-begun>4000 or(C/'cancel.request').exists():raise RuntimeError('fixture_wall_or_cancel')
 if shutil.disk_usage(B).free<16*1024**3 or _allocated_output_bytes(O)>96*1024**2:raise RuntimeError('fixture_disk_bound')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(repr(e));write(O/'watchdog-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 linkfile=target/'link.txt';flagsfile=target/'flags.make';original=shlex.split(linkfile.read_text());cwd=build/'Tests/Integration/Libraries';compiler=Path(original[0]);flags={line.split('=',1)[0].strip():shlex.split(line.split('=',1)[1])for line in flagsfile.read_text().splitlines()if line.startswith(('CXX_DEFINES =','CXX_INCLUDES =','CXX_FLAGS ='))};support=[];link=[];inserted=False;obj=O/'AdditionalStorageProfiles.o';exe=O/'bin/Test_PulseLib_AdditionalStorageProfiles';exe.parent.mkdir();inputs={};fixture=C/'AdditionalStorageProfiles.cpp'
 for token in original:
  if token.endswith('.o'):
   if not inserted:link.append(str(obj));inserted=True
   if any(token.endswith(name)for name in ['Libraries.cpp.o','ConsoleLikeInit.cpp.o','Test_PulseLib_Main.cpp.o']):
    p=(cwd/token).resolve(strict=True);support.append(p);link.append(str(p));inputs[str(p)]=file_record(p)
  else:link.append(token)
 assert len(support)==3 and inserted;output_index=link.index('-o')+1;link[output_index]=str(exe)
 for token in original:
  if token.endswith('.a')or '.so'in token:
   p=Path(token)
   if p.is_file():inputs[str(p.resolve())]=file_record(p)
 for p in [compiler,linkfile,flagsfile,S/'Tests/Integration/Support/ConsoleLikeInit.h',S/'Tests/Integration/Support/ConsoleLikeInit.cpp',S/'Tests/Integration/Libraries/Test_PulseLib_Main.cpp',S/'Libraries/Libraries.cpp',build/'CMakeCache.txt']:inputs[str(p.resolve())]=file_record(p)
 compile_command=[str(compiler),*flags['CXX_DEFINES'],*flags['CXX_INCLUDES'],'-I'+str(S/'Tests/Integration/Libraries'),*flags['CXX_FLAGS'],'-c',str(fixture),'-o',str(obj)];write(O/'build-plan.json',dict(kind='isolated_verbatim_fixture_against_frozen_component_objects',fixture_root_commit=q['fixture_root_commit'],fixture_root_path=q['fixture_root_path'],fixture=file_record(fixture),component_source_closure=closure,compile_command=compile_command,link_command=link,working_directory=str(cwd),immutable_input_files=inputs,full_new_SDK_build_claimed=False,function_bodies_extracted=False))
 for phase,command in [('compile',compile_command),('link',link)]:
  with(O/(phase+'.stdout')).open('xb')as stdout,(O/(phase+'.stderr')).open('xb')as stderr:r=subprocess.run(command,cwd=cwd,stdout=stdout,stderr=stderr,timeout=1200)
  write(O/(phase+'-result.json'),dict(returncode=r.returncode));guard();assert r.returncode==0,phase+'_failed'
 shutil.copyfile(oldrt/'NeuroModelerConsole.ini',exe.parent/'NeuroModelerConsole.ini');artifacts=Path(q['profile_input']);archive_inputs={str(p):file_record(p)for p in artifacts.glob('*.json')};assert len(archive_inputs)==3;results=[]
 for name in ['AsymRmD001C1e9F2000','TauH0C25e11F2000','SymInhC1e9F2000']:
  case=O/name;case.mkdir();os.environ.update(TIMELEARNER_ARCHIVE_TEST_DIR=str(artifacts),TIMELEARNER_EXECUTION_OUTPUT=str(case/'native'),QT_QPA_PLATFORM='offscreen');manifest=snapshot(S,exe,exe.parent/'NeuroModelerConsole.ini',build/'CMakeCache.txt');write(case/'runtime.json',manifest);arguments=['--gtest_filter=NativeAdditionalStorageProfileFreshImport.'+name,'--gtest_output=xml:'+str(case/'tests.xml')];r=execute(manifest,arguments,exe.parent,case/'process',1800,memory_bytes=4*1024**3,tasks=64,cooperative_capture=True,monitor=guard);write(case/'process-result.json',r);assert r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured';xml=ET.parse(case/'tests.xml').getroot();cases=xml.findall('.//testcase');assert len(cases)==1 and cases[0].get('name')==name and all(not c.findall('failure')and not c.findall('error')and not c.findall('skipped')for c in cases)and r['execution']=='completed';results.append(dict(name=name,separate_native_process=True,test_xml=file_record(case/'tests.xml')));guard()
 case=O/'default-suite-without-external-archives';case.mkdir();os.environ.pop('TIMELEARNER_ARCHIVE_TEST_DIR',None);os.environ['TIMELEARNER_EXECUTION_OUTPUT']=str(case/'native');manifest=snapshot(S,exe,exe.parent/'NeuroModelerConsole.ini',build/'CMakeCache.txt');write(case/'runtime.json',manifest);r=execute(manifest,['--gtest_filter=NativeAdditionalStorageProfileFreshImport.*','--gtest_output=xml:'+str(case/'tests.xml')],exe.parent,case/'process',1800,memory_bytes=4*1024**3,tasks=64,cooperative_capture=True,monitor=guard);write(case/'process-result.json',r);cases=ET.parse(case/'tests.xml').getroot().findall('.//testcase');assert r['all_processes_closed']and r['execution']=='completed'and r['runtime_provenance']=='loaded_files_captured'and len(cases)==3 and all(c.findall('skipped')and not c.findall('failure')and not c.findall('error')for c in cases);guard()
 assert all(file_record(Path(path))==rec for path,rec in archive_inputs.items());profiles=sorted(artifacts.glob('*.json'));write(O/'input-archives.json',archive_inputs)
 assert all(file_record(Path(path))==rec for path,rec in inputs.items())and source_closure(S)==closure and _source_snapshot(A,q['actor_commit'])==before and _source_snapshot(S,closure['root']['head'])==source_before;guard();report=dict(kind='timelearner_additional_storage_profile_native_fixture_result',schema_version=1,tests=3,failures=0,skipped=0,full_verbatim_fixture_compiled=True,real_Rdk_Environment_and_storage=True,profile_archives=[file_record(p)for p in profiles],component_source_closure=closure,fixture_root_commit=q['fixture_root_commit'],static_libraries_and_common_fixture_objects_reused=True,full_new_SDK_build_claimed=False,legacy_waveform_equivalence_checked=False,fresh_process_import_checked=True,general_suite_without_external_archives_skips_explicit_import_cases=True,private_classes_initially_absent=True,semantic_identity_and_growth_checked=True,cases=results,training_performed=False,scientific_verdict=None);write(O/'report.json',report)
 arc=Path(q['archive']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];dependency=arc/q['sdk_source_catalogue'];assert file_record(dependency)['sha256']==q['sdk_source_catalogue_sha256'];files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','producer/AdditionalStorageProfiles.cpp':fixture}
 for p in O.rglob('*'):
  if p.is_file()and not p.is_symlink():files['fixture/'+p.relative_to(O).as_posix()]=p
 for path,rec in inputs.items():files['immutable-build-inputs/'+rec['sha256']+'/'+Path(path).name]=Path(path)
 for rec in [rec for case in O.iterdir()if case.is_dir()and(case/'process/loaded-files.json').is_file()for rec in load(case/'process/loaded-files.json')]:files['actual-loaded-files/'+rec['sha256']+'/'+Path(rec['path']).name]=Path(rec['path'])
 for p in profiles:files['input-profiles/'+p.name]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);guard();receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],tests=3,profile_archives=3,SDK_source_dependency=dict(catalogue=file_record(dependency),member_prefix='source-6/'),fixture_root_commit=q['fixture_root_commit'],full_new_SDK_build_claimed=False,fresh_process_import_passed=True,legacy_waveform_pending=True,independent_restore_pending=True,new_scientific_Train=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);time.sleep(2);record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest();write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_automatic_native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Only a new verbatim profile fixture compiled/linked; existing SDK/runtime unchanged.')
