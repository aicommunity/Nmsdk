from pathlib import Path
import csv,hashlib,json,math,os,shutil,subprocess,sys,traceback,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,AR=map(Path,[q[k]for k in('base','actor','archive_root')]);O=B/'readbacks'/q['job_id'];W=B/'readonly-evidence'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.external_archive import resolve,materialize
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
pool=lease=None
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'baseline_reader_worker_changed');before=_source_snapshot(A,q['actor_commit'])
 req(Path(q['native_output']).name==q['native_job'],'baseline_reader_source_path_job_mismatch')
 req(shutil.disk_usage(W).free>=32*1024**3+128*1024**2,'Elder_bounded_reader_admission')
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(AR,'read'),(W,'write'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=160*1024**2))
 catalogue=json.loads(resolve(q['catalogue'],AR).read_bytes());req(catalogue['observed_tests']==20 and not catalogue['actual_failed_test_ids']and catalogue['passed_cases']==20 and catalogue['candidate_accepted']is True,'rejected_reader_wrong_catalogue')
 for name in('bundle.json','primary.tar.xz'):materialize(catalogue['objects'][name],W/name,AR)
 manifest=json.loads((W/'bundle.json').read_bytes());restoration=restore_native_bundle(W/'bundle.json',W/'restored',compatibility=RETAIN_ALIASES);R=W/'restored'
 members=manifest['members'];req(restoration['archive_members_verified']==len(members)==114,'baseline_reader_incomplete_archive')
 for name,expected in members.items():
  raw=(R/name).read_bytes();req(len(raw)==expected['bytes']and hashlib.sha256(raw).hexdigest()==expected['sha256'],'baseline_reader_member_digest:'+name)
 inventory=json.loads((R/'original-inventory.json').read_bytes());req(inventory['native_kernel_observation']['all_processes_closed']and inventory['outer_controller_cgroup_attested']is False,'baseline_reader_closure_scope')
 original=Path(q['native_output'])
 def logical(path):
  p=Path(path)
  if p.is_relative_to(original):return 'native-output/'+p.relative_to(original).as_posix()
  sdk=Path(q['sdk_home'])/'logs'
  if p.is_relative_to(sdk):return 'sdk-logs/'+p.relative_to(sdk).as_posix()
  p=p.relative_to(Path(q['source_base']));req(p.parts[0]in('requests','readbacks'),'baseline_reader_unexpected_original_role');return p.as_posix()
 for row in inventory['regular_files']:
  expected=members[logical(row['path'])];req(expected['bytes']==row['record']['size']and expected['sha256']==row['record']['sha256'],'baseline_reader_original_record_join')
 for row in inventory['symbolic_aliases']:
  expected=members[logical(row['source'])];req(expected['bytes']==row['resolved']['size']and expected['sha256']==row['resolved']['sha256'],'baseline_reader_alias_byte_join')
 req(len(inventory['regular_files'])+len(inventory['symbolic_aliases'])+5==len(members) and len(inventory['symbolic_aliases'])==1,'baseline_reader_original_namespace')
 xmls=list((R/'native-output').rglob('native.xml'));req(len(xmls)==1,'baseline_reader_JUnit_identity');cases=ET.parse(xmls[0]).findall('.//testcase');ids=[c.attrib['classname']+'.'+c.attrib['name']for c in cases]
 native_request=json.loads((R/'requests'/q['native_job']/'request.json').read_bytes());req(len(ids)==len(set(ids))==20 and set(ids)==set(native_request['expected_test_ids']),'baseline_reader_JUnit_case_set')
 failures={identity for identity,case in zip(ids,cases)if case.findall('failure')};req(failures==set(q['expected_failed_test_ids'])and len(failures)==0,'baseline_reader_expected_negative_case_set');req(not any(case.findall('skipped')or case.findall('error')for case in cases),'baseline_reader_censored_JUnit')
 csvs=list((R/'native-output').rglob('*-healthy.csv'));req(len(csvs)==4,'baseline_reader_healthy_waveforms_missing');waves=[]
 for p in sorted(csvs):
  rows=list(csv.DictReader(p.open('r',encoding='utf8',newline='')));req(len(rows)==1000,'baseline_reader_waveform_length');maximum=maximum_difference=0.
  for i,row in enumerate(rows):
   req(set(row)=={'time_s','input','before','after'},'baseline_reader_waveform_schema');v={k:float(x)for k,x in row.items()};req(all(math.isfinite(x)for x in v.values()),'baseline_reader_nonfinite_waveform');req(abs(v['time_s']-i/2000.)<1e-15,'baseline_reader_time_axis')
   difference=abs(v['before']-v['after']);req(difference<=4*max(math.ulp(v['before']),math.ulp(v['after'])),'baseline_reader_response_changed');maximum=max(maximum,abs(v['before']));maximum_difference=max(maximum_difference,difference)
  req(maximum>1e-8,'baseline_reader_vacuous_zero_response');waves.append(dict(path=p.relative_to(R).as_posix(),samples=len(rows),maximum=maximum,max_abs_difference=maximum_difference))
 baseline=json.loads(resolve(q['baseline_catalogue'],AR).read_bytes());baseline_manifest=json.loads(resolve(baseline['objects']['bundle.json'],AR).read_bytes())
 for p in csvs:
  name=p.relative_to(R).as_posix();req(members[name]==baseline_manifest['members'][name],'accepted_healthy_replay_changed_from_baseline')
 git=[]
 for i,p in enumerate(sorted((R/'control-Git').glob('*.bundle'))):
  target=W/('Git-'+str(i));subprocess.run(['git','init','-q',str(target)],check=True,capture_output=True);subprocess.run(['git','-C',str(target),'bundle','verify',str(p)],check=True,capture_output=True);subprocess.run(['git','-C',str(target),'fetch','--no-tags',str(p),'HEAD'],check=True,capture_output=True);head=subprocess.check_output(['git','-C',str(target),'rev-parse','FETCH_HEAD'],text=True).strip();git.append(dict(bundle=p.name,commit=head))
 req(len(git)==len(q['control_commits']) and {v['commit']for v in git}==set(q['control_commits']),'baseline_reader_control_Git')
 req(_source_snapshot(A,q['actor_commit'])==before and _allocated_output_bytes(W)<=128*1024**2 and shutil.disk_usage(W).free>=32*1024**3,'baseline_reader_source_or_disk_changed')
 write('terminal.json',dict(execution='completed',validity='independent_stdlib_JUnit_CSV_and_Git_accepted_scoped_candidate_verification',catalogue=q['catalogue'],members_verified=len(members),original_regular_records_verified=len(inventory["regular_files"]),original_symbolic_alias_records_verified=1,actual_JUnit_cases=20,actual_failed_cases=0,passed_cases=20,candidate_accepted=True,baseline_healthy_waveforms_identical=True,waveforms=waves,control_Git=git,original_M40_kernel_observation_retained=True,local_reader_kernel_not_substituted_for_M40=True,outer_controller_cgroup_attested=False,primary_storage='M40_4TB',new_Native_calls=0,new_scientific_Train=False,whole_plan_complete=False))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if lease:pool.release(lease['token'],note='Bounded independent archived baseline reader ended; sources retained.')
