from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,traceback,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR=map(Path,[q[k]for k in('base','actor','archive_root')]);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();W=O/'workspace';W.mkdir();sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_evidence import audit_probe
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
pool=publication=lease=dl=None
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'scalar4_reader_worker_changed');before=_source_snapshot(A,q['actor_commit'])
 req(shutil.disk_usage(B).free>=25*1024**3 and shutil.disk_usage(AR).free>=8*1024**3+2*1024**2,'scalar4_reader_initial_floor')
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');publication=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(AR,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=512*1024**2))
 dl=publication.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**2))
 catpath=resolve(q['source_catalogue'],AR);cat=load(catpath);named=AR/q['source_named_catalogue'];req(file_record(named)['sha256']==q['source_catalogue']['sha256'],'scalar4_reader_named_source_changed')
 req(cat['members']==122 and cat['observed_tests']==4 and cat['actual_loaded_files']==28,'scalar4_reader_source_scope')
 for name,key in [('bundle.json','bundle'),('primary.tar.xz','primary')]:shutil.copyfile(resolve(cat[key],AR),W/name)
 bundle=load(W/'bundle.json');restoration=restore_native_bundle(W/'bundle.json',W/'restored',compatibility=RETAIN_ALIASES);R=W/'restored';members=bundle['members'];req(restoration['archive_members_verified']==len(members)==122,'scalar4_reader_member_set')
 inv=load(R/'original-inventory.json');req(inv['native_kernel_observation']['all_processes_closed']and inv['outer_controller_cgroup_reattested']is False,'scalar4_reader_kernel_scope')
 def logical(path):
  p=Path(path);native=Path(q['native_output'])
  if p.is_relative_to(native):return 'native-output/'+p.relative_to(native).as_posix()
  p=p.relative_to(Path(q['source_base']));req(p.parts[0]in('requests','readbacks'),'scalar4_reader_source_role');return p.as_posix()
 for row in inv['source_records']:
  r=members[logical(row['path'])];req(r['bytes']==row['record']['size']and r['sha256']==row['record']['sha256'],'scalar4_reader_original_record_join')
 for row in inv['aliases']:
  r=members[logical(row['path'])];req(r['bytes']==row['target']['size']and r['sha256']==row['target']['sha256'],'scalar4_reader_alias_join')
 rt=load(R/'runtime/runtime.json');loaded=load(R/'native-output/gate/process/loaded-files.json');req(len(loaded)==28,'scalar4_reader_loaded_set')
 for row in inv['actual_runtime_byte_records']:
  rec=row['resolved'];p=R/'runtime-bytes'/rec['sha256']/Path(rec['path']).name;f=file_record(p);req(f['size']==rec['size']and f['sha256']==rec['sha256'],'scalar4_reader_loaded_bytes')
 req(len(inv['actual_runtime_byte_records'])==29 and all(any(r['declared']['sha256']==v['sha256']and r['declared']['size']==v['size']for r in inv['actual_runtime_byte_records'])for v in loaded),'scalar4_reader_all_loaded_bytes')
 fixture=file_record(R/'runtime/NativeModelEditor.cpp');req(fixture['size']==q['fixture']['bytes']and fixture['sha256']==q['fixture']['sha256'],'scalar4_reader_fixture')
 xmls=list((R/'native-output').rglob('native.xml'));req(len(xmls)==1,'scalar4_reader_JUnit_identity');cases=ET.parse(xmls[0]).findall('.//testcase');ids=[v.attrib['classname']+'.'+v.attrib['name']for v in cases]
 req(len(ids)==len(set(ids))==4 and set(ids)==set(cat['expected_test_ids'])and not any(v.findall('failure')or v.findall('error')or v.findall('skipped')for v in cases),'scalar4_reader_JUnit_case_set')
 reports=[]
 for topology in('Classic','Branch'):
  for f in(2000,20000):
   prefix=topology+'_'+str(f)+'_N0_cold_mode1_learner1_inputs2';N=R/'native-output/gate/native';construction=load(N/(prefix+'_construction.json'));req(construction['status']=='constructed'and not construction['reason'],'scalar4_reader_construction_status')
   model=load(N/(prefix+'_preserved_model.json'));req(model['valid']and not model['diagnostics']and canonical_model_sha256(model['model'])==model['sha256'],'scalar4_reader_semantic_model_hash')
   phases=[]
   for phase in(2,4):
    p=N/(prefix+'_probe_'+str(phase)+'_evidence.json');packet=load(p);audit=audit_probe(packet,p.with_name(p.name.replace('_evidence.json','.csv')));req(audit['valid_observation']and audit['trace_checked'],'scalar4_reader_probe_invalid');write(prefix+'-probe'+str(phase)+'-audit.json',audit)
    spec=packet['observation']['specification'];req(spec['peak_selection']=='assigned_burst_wave'and spec['stimulus_profile']['frequency_hz']==f and len(spec['expected_stimulus_ids'])==2,'scalar4_reader_probe_protocol')
    if phase==4:req(packet['prepared']['base_model_revision']==model['sha256'],'scalar4_reader_final_probe_model_join')
    phases.append(dict(phase=phase,trial_id=audit['trial_id'],sample_count=audit['sample_count'],valid=True,trace_checked=True))
   reports.append(dict(topology=topology,frequency_hz=f,learner_structure_build_mode=1,neuron_structure_build_mode=1,model_revision=model['sha256'],probes=phases,native_assertions='ColdModel: heterogeneous C and individual Rs survive forced class setter/Build, pointer identities preserved, Reset/UnInit/Init preserve semantic model, final native assigned burst valid'))
 write('probe-and-model-report.json',dict(cases=reports,actual_native_tests=4,valid_primary_probes=8,semantic_model_hashes_verified=4))
 git=[]
 for i,p in enumerate(sorted((R/'control-Git').glob('*.bundle'))):
  target=W/('Git-'+str(i));subprocess.run(['git','init','-q',str(target)],check=True,capture_output=True);subprocess.run(['git','-C',str(target),'bundle','verify',str(p)],check=True,capture_output=True);subprocess.run(['git','-C',str(target),'fetch','--no-tags',str(p),'HEAD'],check=True,capture_output=True);git.append(dict(bundle=p.name,commit=subprocess.check_output(['git','-C',str(target),'rev-parse','FETCH_HEAD'],text=True).strip()))
 req(len(git)==3 and {r['commit']for r in git}==set(q['source_control_commits']),'scalar4_reader_control_Git')
 req(_source_snapshot(A,q['actor_commit'])==before and _allocated_output_bytes(O)<=512*1024**2 and shutil.disk_usage(B).free>=24*1024**3,'scalar4_reader_final_source_or_floor')
 report=dict(kind='timelearner_current_scalar4_independent_native_archive_reader',schema_version=1,source_catalogue=q['source_catalogue'],source_members_verified=122,actual_JUnit_cases=4,valid_primary_probes=8,semantic_model_hashes_verified=4,actual_loaded_byte_files_verified=28,compiler_bytes_verified=True,original_regular_records_verified=len(inv['source_records']),aliases_verified=len(inv['aliases']),cases=reports,control_Git=git,original_M40_kernel_observation_retained=True,local_kernel_not_substituted_for_original=True,outer_controller_cgroup_reattested=False,new_Native_calls=0,new_scientific_Train=False,whole_plan_complete=False)
 write('report.json',report);bp=O/'reader-control.bundle';subprocess.run(['git','-C',str(C),'bundle','create',str(bp),'HEAD'],check=True,capture_output=True);files={'control/request.json':C/'request.json','control/worker.py':C/'worker.py','control/source.bundle':bp}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'receipt-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(O/'receipt-primary'/n,AR)for n in('bundle.json','primary.tar.xz')};catalogue=dict(report,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'])
 write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR);named=AR/q['output_named_catalogue'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,catalogue,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'scalar4_reader_named_output_changed')
 write('terminal.json',dict(execution='completed',validity='independent_122members_4Native_tests_8production_probe_audits_4model_hashes_28loaded_bytes',catalogue=ref,named_catalogue=file_record(named),new_Native_calls=0,new_scientific_Train=False,whole_plan_complete=False))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if dl:publication.release(dl['token'],note='Current scalar4 independent reader receipt publication ended.')
 if lease:pool.release(lease['token'],note='Independent current scalar4 archive verification ended without Native replay.')
