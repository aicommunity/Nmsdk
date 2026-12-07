from pathlib import Path,PurePosixPath
import os,sys,json,hashlib,subprocess,datetime,xml.etree.ElementTree as ET,base64,io,shutil
assert sys.argv[1:]==['--publish-closed206']
BASE=Path('/home/user/timelearner-refactor');JOB='s07-composite-archive-elder-normal-a3';ROOT='6dacdb3d4fb3245649aba3a5d69ba8f83f611c8e';PULSE='f925e37247bb987980fce80da47831a1c31d04c9';BIN='918ae5e1a2d6085b9ff148f7162eb9e744126592';RDK='d6c9df759a3ee20ad42fa0a83841f19385fba60a'
SOURCE=BASE/'source-integrated-acceptance-normal-a1';BUILD=BASE/'build-integrated-acceptance-normal-a1';TOOL=BASE/'source-composite-archive-root-elder-a3';PULSEDONOR=BASE/'source-composite-archive-pulse-elder-a1';RESOURCES=BASE/'source-composite-archive-bin-elder-a1';OUT=BASE/'readbacks'/JOB;CONTAINER=Path(str(OUT)+'-container');RUNTIME=BASE/('runtime-'+JOB);OLD=BASE/'runtime-s07-composite-archive-elder-normal-a2';OLDER=BASE/'runtime-s07-matched-omission-elder-a4'
EXTRAOLD=BASE/'runtime-s07-composite-archive-elder-normal-a1'
CODECOLD=BASE/'runtime-s07-matched-codec-elder-a1'
sys.dont_write_bytecode=True;sys.path.insert(0,str(TOOL));os.environ['GIT_OPTIONAL_LOCKS']='0';os.environ['GIT_NO_LAZY_FETCH']='1'
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import source_closure,runtime_content_identity,digest_json
load=lambda p:json.loads(p.read_text());digest=lambda b:hashlib.sha256(b).hexdigest()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as s:
  for b in iter(lambda:s.read(1024**2),b''):h.update(b)
 return h.hexdigest()
def rec(p):return {'bytes':p.stat().st_size,'sha256':sha(p)}
def inv(p):return {v.relative_to(p).as_posix():rec(v) for v in p.rglob('*') if v.is_file()}
def git(p,*a,data=None):return subprocess.check_output(['git','-C',str(p),*a],input=data,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1'))
registry=Reservations.open_existing(BASE/'resource-reservations.sqlite3')
def fresh():
 c=inspect(CONTAINER);rows=[r for r in registry.inspect()['leases'] if r['job_id']==JOB];assert c['all_processes_closed'] and c['state']['MainPID']=='0' and not c['state']['ControlGroup'] and not Path('/sys/fs/cgroup'+c['binding']['control_group']).exists() and len(rows)==1 and rows[0]['state']=='released'
 assert c['binding']['unit']=='timelearner-2d975306-4b77-4b3a-806d-3dc49a434a16.service' and c['binding']['invocation_id']=='48a5c775770248f194c3ef5670f4b1e5' and c['binding']['request_sha256']=='68bfae505b0bd86e06d9433da363479302a7d84a60580fe7e66ac1cd2224bd4d'
 return {'closure':c,'lease':rows[0]}
closed=fresh();supervisorLog=(BASE/'readbacks/launch-composite-archive-elder-normal-a3.log').read_text();startRecord=json.loads(next(line.removeprefix('STARTED ') for line in supervisorLog.splitlines() if line.startswith('STARTED ')));assert startRecord==closed['closure']['binding'];assert (CONTAINER/'supervisor-source.py').read_bytes()==Path('/tmp/timelearner-composite-archive-elder-normal-a3-supervisor.py').read_bytes()
assert (CONTAINER/'reservation-final.json').exists() and 'CLOSED ' in (BASE/'readbacks/launch-composite-archive-elder-normal-a3.log').read_text();terminal=load(OUT/'terminal.json');passed=terminal['composite_archive_gate_passed'];assert terminal['expected_cpp_cases']==206
stage=BASE/'publication-composite-archive-elder-normal-a3'/'observer-a3';stage.mkdir(parents=True,exist_ok=False)
def write(name,value):
 p=stage/name;assert not p.exists();p.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8');return p
beforeOut=inv(OUT);beforeController=inv(CONTAINER);assert git(TOOL,'rev-parse','HEAD').decode().strip()==ROOT and git(PULSEDONOR,'rev-parse','HEAD').decode().strip()==PULSE and git(RESOURCES,'rev-parse','HEAD').decode().strip()==BIN
closure=source_closure(SOURCE);assert closure['root']['head']==ROOT and closure['Libraries/Nmsdk-PulseLib']['head']==PULSE and closure['Rdk']['head']==RDK and closure['Bin']['head']==BIN and all(not row['status'] and (name=='root' or row['head']==row['recorded_gitlink']) for name,row in closure.items());write('source-postclosure.json',closure)
ledger=load(OUT/'source-hashes-before-build.json');repositories={name:SOURCE/name for name in closure if name!='root'};repositories['root']=TOOL;repositories['Libraries/Nmsdk-PulseLib']=PULSEDONOR;repositories['Bin']=RESOURCES;groups={}
for path,wanted in ledger.items():
 actualPath=SOURCE/path;actualRaw=os.readlink(actualPath).encode() if wanted['git_mode']=='120000' else actualPath.read_bytes();assert len(actualRaw)==wanted['bytes'] and digest(actualRaw)==wanted['sha256'],('postclosure_worktree_bytes',path)
 group='root';relative=path
 for prefix in repositories:
  if prefix!='root' and path.startswith(prefix+'/'):group=prefix;relative=path[len(prefix)+1:];break
 rev=ROOT if group=='root' else closure[group]['head'];groups.setdefault((str(repositories[group]),rev),[]).append((relative,wanted))
checks=[]
for (repository,rev),rows in groups.items():
 packed=git(repository,'cat-file','--batch',data=b''.join((row['git_blob']+'\n').encode() for _,row in rows));stream=io.BytesIO(packed)
 for relative,wanted in rows:
  header=stream.readline().split();assert len(header)==3 and header[1]==b'blob' and header[0].decode()==wanted['git_blob'];size=int(header[2]);raw=stream.read(size);assert stream.read(1)==b'\n' and len(raw)==wanted['bytes'] and digest(raw)==wanted['sha256'],(repository,relative)
 assert not stream.read();checks.append({'repository':repository,'commit':rev,'files':len(rows)})
write('captured-source-git-verification.json',{'files':len(ledger),'repositories':checks,'all_materialized_source_bytes_match_pinned_Git':True,'actual_postclosure_worktree_bytes_verified':True,'Docs_Reports_and_Bin_omission_scope':load(OUT/'source-materialization.json')})
cache=(BUILD/'CMakeCache.txt').read_bytes();assert cache==(OUT/'CMakeCache-after.txt').read_bytes();(stage/'CMakeCache-postclosure.txt').write_bytes(cache)
assert b'RDK_USE_LLM:BOOL=OFF' in cache and b'RDK_LLM_BUILD_EMBEDDED:BOOL=OFF' in cache and b'FETCHCONTENT_FULLY_DISCONNECTED:BOOL=ON' in cache and b'CMAKE_BUILD_TYPE:STRING=Release' in cache and b'-fsanitize=address' not in cache
write('source-capture-ready.json',{'compiled_root':ROOT,'PulseLib':PULSE,'Bin':BIN,'Rdk':RDK,'source_files':len(ledger),'source_Git_repositories':checks,'CMakeCache_sha256':digest(cache),'capture_phase':'postclosure_before_next_cache_mutation','new_build_or_model_run':False});print('SOURCE_CAPTURE_READY',ROOT,len(ledger),flush=True)
current=inv(RUNTIME);old=inv(OLD);older=inv(OLDER);extraOld=inv(EXTRAOLD);codecOld=inv(CODECOLD);write('runtime-codec-protected-postclosure.json',codecOld);assert codecOld==load(OUT/'codec-protected-runtime-before.json')==load(OUT/'codec-protected-runtime-after.json');write('runtime-previous-A1-postretirement-postclosure.json',extraOld);assert extraOld==load(OUT/'extra-old-runtime-before.json')==load(OUT/'extra-old-runtime-after.json');write('runtime-current-postclosure.json',current);write('runtime-previous-A2-postclosure.json',old);write('runtime-older-omission-postclosure.json',older)
assert old==load(OUT/'previous-runtime-before.json')==load(OUT/'previous-runtime-after.json') and older==load(OUT/'older-runtime-before.json')==load(OUT/'older-runtime-after.json')
if (OUT/'current-runtime-before.json').exists():assert current==load(OUT/'current-runtime-before.json')
if (OUT/'current-runtime-after.json').exists():assert current==load(OUT/'current-runtime-after.json')
resources={}
for folder in ['RTlibs','ClDesc','WatchPresets']:
 for p in (RESOURCES/folder).rglob('*'):
  if p.is_file():resources[p.relative_to(RESOURCES).as_posix()]=rec(p)
assert resources==load(OUT/'resource-files-before.json');write('resource-files-postclosure.json',resources)
if (OUT/'resource-files-after.json').exists():assert resources==load(OUT/'resource-files-after.json')
metadata=load(OUT/'registry-metadata-before-after.json');assert metadata['before']==metadata['after'] and metadata['unchanged']
expected=load(OUT/'expected-literal-inventory.json');wanted=[v for row in expected['files'].values() for v in row['ids']];assert len(wanted)==len(set(wanted))==206 and expected['root']==ROOT
nested=expected['archive_contract']['source_sha256'];actualTu=expected['files']['Test_PulseLib_CompositeTraining.cpp']['sha256'];assert nested==actualTu=='44acf89749caa4ff7644ffbba6726a60a8f6b8de91398679e52a61ecd39f1cca';write('input-contract-source-hash-verification.json',{'nested_archive_contract_source_sha256':nested,'actual_pinned_Git_TU_sha256':actualTu,'all206_IDs_and_file_TU_hash_match_actual_Git':True,'historical_A2_stale_nested_metadata_not_copied':True})
junit=[];observed=[];failed=[];loaded={};leafClosures=[];notices=[]
for specPath in sorted(OUT.glob('*-spec.json')):
 spec=load(specPath);name=specPath.name.removesuffix('-spec.json');folder=OUT/name;gate={'name':name,'expected_ids':spec['expected_test_ids'],'maximum_wall_seconds':spec['maximum_wall_seconds']};xml=folder/'native.xml';resultPath=OUT/(name+'-result.json')
 if resultPath.exists():gate['result']=load(resultPath)
 if xml.exists():
  cases=list(ET.parse(xml).getroot().iter('testcase'));rows=[]
  for case in cases:
   identity=case.attrib['classname']+'/'+case.attrib['name'];errors=[{'tag':tag,'attributes':v.attrib,'text':v.text or ''} for tag in ['failure','error','skipped'] for v in case.findall(tag)];row={'id':identity,'status':case.get('status'),'result':case.get('result'),'errors':errors};rows.append(row);observed.append(identity)
   if errors:failed.append({'gate':name,**row})
  gate['JUnit']=rows;gate['JUnit_file']=rec(xml)
 processPath=folder/'process/result.json'
 if processPath.exists():
  process=load(processPath);gate['process']=process;runtimeManifest=load(folder/'process/runtime.json');assert digest_json(runtime_content_identity(runtimeManifest))==runtimeManifest['runtime_fingerprint']==process['runtime_fingerprint']
  actual=load(folder/'process/loaded-files.json') if (folder/'process/loaded-files.json').exists() else []
  for row in actual+[runtimeManifest['executable'],runtimeManifest['app_ini']]:
   p=Path(row['path']);record={'bytes':row['size'],'sha256':row['sha256']}
   if row['path'] not in loaded:assert rec(p)==record;loaded[row['path']]=record
   else:assert loaded[row['path']]==record
  gate['actual_loaded_file_records']=len(actual);assert not any('libasan' in row['path'] for row in actual)
  request=load(folder/'process/contained/request.json');assert request['environment']['TIMELEARNER_COMPOSITE_OUTPUT']==str(folder/'native-composite');gate['actual_archive_output']=request['environment']['TIMELEARNER_COMPOSITE_OUTPUT']
  diagnostics=process['operational_diagnostics'];notices.append({'gate':name,'original_status':diagnostics.get('status'),'error_records':diagnostics.get('error_records'),'warning_records':diagnostics.get('warning_records'),'stderr':(folder/'process/stderr.log').read_text(errors='replace')})
 contained=folder/'process/contained'
 if (contained/'request.json').exists():
  state=inspect(contained);assert state['all_processes_closed'] and state['state']['MainPID']=='0' and not state['state']['ControlGroup'] and not Path('/sys/fs/cgroup'+state['binding']['control_group']).exists();leafClosures.append({'gate':name,'closure':state})
 junit.append(gate)
assert len(observed)==len(set(observed)) and set(observed)<=set(wanted)
if passed:
 assert terminal['built'] and not terminal['heartbeat_errors'] and not (OUT/'exception.json').exists() and len(junit)==len(leafClosures)==96 and set(observed)==set(wanted) and not failed
 assert all(g['result']['validity']=='valid' and g['result']['assertion_status']=='passed' and g['process']['returncode']==0 and g['process']['all_processes_closed'] and g['process']['runtime_provenance']=='loaded_files_captured' for g in junit)
 assert terminal['actual_audited_assertion_passed_cpp_cases']==terminal['audited_completed_cpp_cases']==terminal['fully_passed_gate_cpp_cases']==206 and not terminal['actual_audited_failed_cpp_ids']
 assert ledger==load(OUT/'fixture-source-hashes.json')
write('native-junit-process-loaded-files.json',{'gates':junit,'observed_ids':observed,'failed_assertions':failed,'actual_loaded_files':loaded});write('original-operational-diagnostics.json',notices)
# Verify physical external CSV mirrors against embedded original bytes; this is metadata integrity, not independent geometry/scalar replay.
archiveRoot=OUT/'archive-native23/native-composite';bundleReports=[]
for name in expected['archive_contract']['required_actual_bundles']:
 folder=archiveRoot/name
 if not (folder/'composite-measurements/index.json').exists():
  assert not passed;bundleReports.append({'name':name,'present':False});continue
 document=load(folder/'composite-measurements/index.json');assert type(document['schema_version']) is int and document['schema_version']==1;embedded={}
 for key,row in document['primary_blobs'].items():
  raw=base64.b64decode(row['base64'],validate=True);assert digest(raw)==key and len(raw)==row['bytes'];embedded[key]=raw
 references=[]
 for index,row in enumerate(document['records']):
  assert load(folder/('composite-measurements/group-%06d.json'%(index+1)))==row
  for rawtrial in row['raw_trials']:
   ref=rawtrial['primary_ref'];rel=ref['relative_path'];path=PurePosixPath(rel);assert not path.is_absolute() and '..' not in path.parts and '\\' not in rel and ':' not in rel;data=(folder/rel).read_bytes();assert len(data)==ref['bytes'] and digest(data)==ref['sha256'] and data==embedded[ref['sha256']];references.append({'relative_path':rel,'bytes':len(data),'sha256':digest(data)})
 assert set(embedded)=={v['sha256'] for v in references} and {v['relative_path'] for v in references}=={p.relative_to(folder).as_posix() for p in folder.rglob('*.csv')}
 for rel in ['initial-configuration.json','runtime-plan.json','after-model.json','boundary-math.json']:assert (folder/rel).is_file()
 bundleReports.append({'name':name,'present':True,'records':len(document['records']),'raw_csv_references':references,'index':rec(folder/'composite-measurements/index.json'),'document_artifact_id':document['artifact_document_sha256'],'reference_group_ids':document['reference_group_ids'],'final_group_ids':document['final_group_ids'],'metadata_mirrors_verified':True})
write('actual-six-archive-integrity.json',{'bundles':bundleReports,'independent_python_geometry_or_scalar_replay':False,'cpp_strict_decoder23_in_native_JUnit':passed,'no_reconstructed_primary':True})
closureAfter=fresh();disk=load(CONTAINER/'disk-guard-final.json');assert disk['outer_closed'] and disk['all_recorded_leaf_groups_closed']
if passed:assert not disk['guard_triggered'] and disk['leaf_groups']==96
facts={'kind':'current_composite_service_archive_normal206_gate' if passed else 'current_composite_service_archive_normal206_failed_attempt','schema_version':1,'root':ROOT,'pulse':PULSE,'Bin':BIN,'Rdk':RDK,'host':'10.245.1.11','original_terminal_passed':passed,'built':terminal['built'],'expected_cpp_cases':206,'observed_JUnit_cases':len(observed),'observed_failed_assertions':len(failed),'native_leaf_gates_observed':len(junit),'fresh_closed_leaf_kernel_groups':len(leafClosures),'outer_kernel_closed':True,'whole_worker_reservation_released':True,'actual_archive_bundles_present':sum(r['present'] for r in bundleReports),'actual_csv_primary_mirrors_verified':sum(len(r.get('raw_csv_references',[])) for r in bundleReports),'actual_source_files_Git_verified':len(ledger),'source_repositories':checks,'actual_loaded_files_hash_verified':len(loaded),'previous_A2_A1_postretirement_codec_and_omission_four_runtimes_before_after_postclosure_equal':True,'prior_A2_negative_evidence':'153751c4b3a3b2c0a25f10540265b41233197f7c','prior_A1_retirement_evidence':'e86b5081515efa75a4195c264866be23e8a79f56','prior_A1_negative_evidence':'9b9a38f1a5d8842ada5e167d9bdbf33bd24b6381','current_runtime_file_freeze_verified':(OUT/'current-runtime-before.json').exists(),'resource_before_after_postclosure_equal':True,'materialized_resource_files':len(resources),'original_operational_diagnostics_preserved':True,'direct_production_COMPOSITE_OUTPUT_route':True,'adapter_or_monkeypatch_used':False,'RDK_USE_LLM':False,'ASan_gate':False,'full_Configs_campaign_materialized':False,'actual_native_archive_bundles_captured':sum(r['present'] for r in bundleReports),'six_bundle_capture_complete':all(r['present'] for r in bundleReports),'archive_cases_observed':sum(i.startswith('NativeCompositeArchive/') for i in observed),'growth_cases_observed':sum(i.startswith('NativeCompositeWindowLimitation/') for i in observed),'source_guard_cases_observed':sum(i.startswith('NativeCompositeSourceGuard/') for i in observed),'not_run_cpp_cases':len(set(wanted)-set(observed)),'growth_primary_scope':'Two diagnostic topologies/four stages per completed growth control; original partial/missing results preserved if attempt failed.','independent_portable_scalar_geometry_replay':False,'package5_accepted':False,'scientific_verdict':None,'whole_plan_complete':False,'new_build_or_model_run_during_publication':False,'prior_metadata_collector_stdin_file_error_preserved':True,'prior_collector_mapping_negative_evidence':'90af73022c3c0955eaafa368ef5a7e00702147b1','prior_collector_mapping_error':'observer-a2 included A2 supervisor.log under A3 label; original90af preserved, not accepted as fully verified A3 publication.','actual_supervisor_log_binding_verified':startRecord,'original_numeric_attempt_not_rerun_or_reclassified':True,'disk_guard':disk,'new_A3_budget':load(OUT/'warm-disk-budget-review.json'),'execution_order':load(OUT/'execution-order.json'),'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
write('verification.json',facts);write('fresh-kernel-closures-and-lease.json',{'worker':closed,'leaves':leafClosures,'worker_after_observer':closureAfter});(stage/'publisher-source.py').write_bytes(Path(__file__).read_bytes())
files={}
for label,folder in [('worker',OUT),('controller',CONTAINER),('observer',stage),('failed-observer-a1',BASE/'publication-composite-archive-elder-normal-a3/observer-a1'),('failed-observer-a1-input',BASE/'publication-composite-archive-elder-normal-a3/failed-observer-a1-input'),('failed-observer-a2',BASE/'publication-composite-archive-elder-normal-a3/observer-a2')]:
 for path in folder.rglob('*'):
  if path.is_file() and (label!='failed-observer-a2' or (path.name!='evidence.pack' and 'packed' not in path.relative_to(folder).parts)):files[JOB+'/'+label+'/'+path.relative_to(folder).as_posix()]=path
for label in ['worker','supervisor']:
 path=Path('/tmp/timelearner-composite-archive-elder-normal-a3-'+label+'.py');files[JOB+'/original-producers/'+path.name]=path
files[JOB+'/failed-observer-a2/misbound-supervisor-original-A2.log']=BASE/'readbacks/launch-composite-archive-elder-normal-a2.log'
assert (OUT/'producer.txt').read_bytes()==Path('/tmp/timelearner-composite-archive-elder-normal-a3-worker.py').read_bytes();files[JOB+'/supervisor.log']=BASE/'readbacks/launch-composite-archive-elder-normal-a3.log'
assert beforeOut==inv(OUT) and beforeController==inv(CONTAINER)
expanded=sum(path.stat().st_size for path in files.values());free=shutil.disk_usage(BASE).free;requiredPublication=512*1024**2+3*(expanded+len(files)*2048)+64*1024**2
write('publication-space-preflight.json',{'free_bytes':free,'frozen_expanded_member_bytes':expanded,'member_count':len(files),'required_bytes':requiredPublication,'basis':'512MiB physical floor + three worst-case uncompressed archive/Git representations including headers +64MiB source/provenance headroom; no compression ratio assumed.','passed':free>=requiredPublication})
assert free>=requiredPublication,('publication_space_preflight',free,requiredPublication)
files[JOB+'/observer/publication-space-preflight.json']=stage/'publication-space-preflight.json'
bundle=create_native_bundle(files,stage/'packed',dictionary_bytes=32*1024**2);assert beforeOut==inv(OUT) and beforeController==inv(CONTAINER) and shutil.disk_usage(BASE).free>=512*1024**2
publication=write('publication-verification.json',{'facts':facts,'original_worker_and_controller_unchanged_during_archive':True,'fresh_worker_after_archive':fresh(),'archive_members':len(files),'compression_dictionary_bytes':32*1024**2})
repo=BASE/'evidence-composite-archive-elder-normal-a3-collector-a3';assert not repo.exists();subprocess.run(['git','init','--quiet',str(repo)],check=True)
for pack in (TOOL/'.git/objects/pack').glob('*.pack'):
 with pack.open('rb') as stream:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True)
(repo/'.git/shallow').write_text(ROOT+'\n')
def rg(*args,data=None):return git(repo,*args,data=data).decode().strip()
prefix='Reports/StructTrain/TimeLearner/'+JOB+'-collector-a3';payloads={prefix+'/primary.tar.xz':(stage/'packed/primary.tar.xz').read_bytes(),prefix+'/bundle.json':(stage/'packed/bundle.json').read_bytes(),prefix+'/verification.json':(stage/'verification.json').read_bytes(),prefix+'/publication-verification.json':publication.read_bytes()}
def tree(previous,changes):
 entries={}
 if previous:
  for raw in git(repo,'ls-tree','-z',previous).split(b'\0'):
   if raw:
    header,name=raw.split(b'\t',1);mode,kind,oid=header.decode().split();entries[name.decode()]=(mode,kind,oid)
 groups={}
 for name,value in changes.items():
  first,sep,rest=name.partition('/')
  if sep:groups.setdefault(first,{})[rest]=value
  else:entries[first]=('100644','blob',rg('hash-object','-w','--stdin',data=value))
 for name,sub in groups.items():
  old=entries.get(name);entries[name]=('040000','tree',tree(old[2] if old else None,sub))
 return rg('mktree','-z','--missing',data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0' for name,(mode,kind,oid) in sorted(entries.items())))
commit=rg('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(rg('rev-parse',ROOT+'^{tree}'),payloads),'-p',ROOT,data=b'Preserve current normal206 native composite archive gate and primary evidence\n');rg('update-ref','refs/heads/evidence',commit);pack=stage/'evidence.pack'
with pack.open('xb') as stream:subprocess.run(['git','-C',str(repo),'pack-objects','--stdout','--revs'],input=(commit+'\n^'+ROOT+'\n').encode(),stdout=stream,check=True)
assert shutil.disk_usage(BASE).free>=512*1024**2
result={'evidence_commit':commit,'parent':ROOT,'prefix':prefix,'archive_members':len(files),'archive_bytes':bundle['archive_bytes'],'archive_sha256':bundle['archive_sha256'],'pack_path':str(pack),'pack':rec(pack),'kind':facts['kind'],'original_terminal_passed':passed};write('publication-result.json',result);print(json.dumps(result),flush=True)