from pathlib import Path
import os,sys,json,hashlib,ast,base64,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='classic-ns-geometry8-native-eval-jump12-20261202';D=T/(job+'-controls');D.mkdir()
origin=json.loads((T/'tl-geometry8-recognition-source-20261202.json').read_bytes())
for role in ['terminal','audit']:
 raw=base64.b64decode(origin[role+'_bytes'],validate=True);assert len(raw)==origin[role]['size']and hashlib.sha256(raw).hexdigest()==origin[role]['sha256'];(D/('source-audit-'+role+'.json')).write_bytes(raw)
proof={k:v for k,v in origin.items()if k not in ('terminal_bytes','audit_bytes')};(D/'source-closure.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
old=T/'M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2-controls'
shutil.copyfile(old/'patterns.json',D/'patterns.json')
text=(old/'recognition-worker.py').read_text('utf8');start=text.index("audit_terminal = Path(q['audit_directory'])/'terminal.json'");end=text.index('begun = time.monotonic()',start)
header='''from Scripts.StructTrain.TimeLearner.external_archive import resolve
audit_terminal=C/'source-audit-terminal.json';catalogue=C/'source-audit-audit.json'
for role,path in [('terminal',audit_terminal),('audit',catalogue)]:
 record=q['source_audit_records'][role];actual=file_record(path)
 require(actual['sha256']==record['sha256']and actual['size']==record['size'],'original_Elder_audit_copy_changed:'+role)
closure=load(C/'source-closure.json');require(closure['audit_controller_closed']and closure['native_source_closure_observed_on']=='Elder'and closure['native_source_closure']['all_processes_closed'],'original_source_closure_not_observed_on_Elder')
source=load(audit_terminal);require(source['execution']=='completed'and source['validity']=='full_primary_audited_and_physical_DATA_projected'and source['new_Train']is False,'full403_audit_required')
audit_record=file_record(audit_terminal);source_audit_record=file_record(catalogue)
patterns=load(C/'patterns.json');require(len(patterns)==8 and sum(p['label']=='target'for p in patterns)==1,'eight_actual_patterns_required')
runtime=Path(q['runtime']);rt_record=file_record(runtime);require(rt_record['sha256']==q['runtime_sha256'],'runtime_changed')
sdk=Path(q['sdk']);runtime_value=load(runtime);require(source_closure(sdk)==runtime_value['source_closure'],'compiled_SDK_changed')
solo=resolve(source['model_DATA'],Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive'),data_root=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData'))
require(source['actual_model_revision']==q['actual_model_revision']and source['source_training_outcome']=='budget_exhausted','actual_stopped_boundary_changed')
receipt=dict(cases=[dict(profile_id='geometry8',training_outcome='budget_exhausted',completed_boundary=False,physical_DATA=dict(output=file_record(solo)))])
snapshot=_source_snapshot(A,q['actor_commit'])
require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_new_bytes'],'whole_output_disk_admission')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');require(pool.capacity['slots']==1 and pool.capacity['memory_bytes']>=10*1024**3,'quantity_capacity_changed')
O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
'''
worker=text[:start]+header+text[end:]
worker=worker.replace(", str(catalogue):source['catalogue'], str(runtime):rt_record",", str(catalogue):source_audit_record, str(runtime):rt_record")
worker=worker.replace("lease = reserve(key+'-preparation', [dict(path=str(v),access=a) for v,a in [(solo.parent,'read'),(k,'write'),(inputs,'write')]], 1024**3, 64*1024**2)","lease = reserve(key+'-preparation', [dict(path=str(v),access=a) for v,a in [(solo.parent,'read'),(k,'write'),(inputs,'write')]], 2*1024**3, 64*1024**2)")
assert "receipt['cases']"in worker and 'exact_profile_pair_required'not in worker and "source['catalogue']"not in worker
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
# The old generic loop binds worker.py and recognition-worker.py separately.
(D/'recognition-worker.py').write_bytes((D/'worker.py').read_bytes())
rt=json.loads((T/'branch-rs-balanced-long16-parallel7-jump12-20261201-controls/request.json').read_bytes())
actor=json.loads((T/'tl-split-archive-contract26-dispatch-20261202.json').read_bytes())['request']
q=dict(kind='timelearner_single_actual_stopped_geometry_DATA_recognition',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,
 actor=actor['actor'],actor_commit=actor['actor_commit'],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),recognition_worker_sha256=hashlib.sha256((D/'recognition-worker.py').read_bytes()).hexdigest(),
 patterns_sha256=hashlib.sha256((D/'patterns.json').read_bytes()).hexdigest(),source_audit_records={r:origin[r]for r in ['terminal','audit']},source_closure_sha256=hashlib.sha256((D/'source-closure.json').read_bytes()).hexdigest(),
 actual_model_revision='0d7764b0839eadda777f0747f007a30ecf81ab02a3403d545b079f935068bb5b',runtime=rt['runtime']['path'],runtime_sha256=rt['runtime']['sha256'],sdk=rt['sdk_source'],algorithm_family='Classic/Ns',
 minimum_free_bytes=32*1024**3,maximum_new_bytes=4*1024**3,whole_wall_seconds=39600,native_evaluation_wall_seconds=9000,native_edit_wall_seconds=900,
 protocol='historical_same_matrix',independent_holdout=False,new_Train=False,source_executor='Elder',evaluation_executor='Jump12',source_closed_on_source_host=True)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
v=dict(request=q,launch=control_dispatch('12',q['base'],job,D,memory=2*1024**3,wall=40000))
(T/'tl-geometry8-native-recognition-dispatch-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=v['launch'],new_Train=False,source_trials_audited=403,planned_native_evaluations=3,expected_observations=24)))
