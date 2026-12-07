from pathlib import Path
import datetime,gc,json,sys,time,traceback
c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(phase):
 p=c/'state.json';q=c/'state.pending.json'
 with q.open('w',encoding='utf-8',newline='\n')as f:json.dump(dict(phase=phase,observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),f)
 __import__('os').replace(q,p)
try:
 request=json.loads((c/'request.json').read_bytes());assert source_closure(s)['root']['head']=='891a75b39b2b020025aedc7e6158f89fd2f25ed2';before=file_record(c/'input/primary.tar.xz');assert before['size']==36518700 and before['sha256']=='9b0d2cc5a3e0ddaae32c06515f1555334ef04f66c2e749cb631b6837d16fdf2d'
 write(c/'helper-provenance.json',{name:file_record(s/'Scripts/StructTrain/TimeLearner'/name)for name in ('native_pipeline_worker.py','stopped_evidence.py','native_evidence.py','n0_length_policy.py','physical_data_projection.py','portable_primary.py')})
 state('independent_Windows_full_primary_restoration');restoration=restore_native_bundle(c/'input/bundle.json',c/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==1523;write(c/'restoration.json',restoration)
 root=c/'restored';runtime=json.loads((root/'controls/runtime.json').read_bytes());assert runtime['source_closure']['root']['head']=='49c4f08cc4cbc4675ce3e6dba160b931ab18d556'and runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head']=='f52713ce3d807c9a0abd8655caff82daba400519'
 native=root/'science/train/native';job=json.loads((native/'job.json').read_bytes());assert job['sha256']=='9ba7d7faa34c0c7de6a831793f439b872db74a67d75919e01399566f75bed54d'
 state('production_complete_training_history_audit');started=time.monotonic();audited=audit_execution('train',native,job);write(c/'primary-audit.json',audited);audit_seconds=time.monotonic()-started;gc.collect()
 state('complete_physical_DATA1_projection_after_primary_audit');projection=project_file(native/'train_stopped_state.json',c/'model-data.json',expected_bytes=866292740,expected_sha256='b584e1af4962aa183b20943f5c3364b996a03bda6a00a69a5658c142154b2cb2');write(c/'projection.json',projection)
 data=json.loads((c/'model-data.json').read_bytes());execution=json.loads((native/'execution.json').read_bytes());assert execution['training_outcome']=='budget_exhausted'and execution['completed_boundary']is False
 assert file_record(c/'input/primary.tar.xz')==before
 write(c/'analysis-result.json',dict(kind='timelearner_actual_Classic_policy4_full_primary_analysis',schema_version=1,execution='completed',validity='valid',full_primary_training_audit=True,restored_members=1523,audit_wall_seconds=audit_seconds,training_outcome='budget_exhausted',completed_boundary=False,training_certificate_verified=False,model_revision=data['model_revision'],selected_parameters=data['parameters'],physical_DATA1=projection,source_Train_root='49c4f08cc4cbc4675ce3e6dba160b931ab18d556',source_PulseLib='f52713ce3d807c9a0abd8655caff82daba400519',Python_auditor_root='891a75b39b2b020025aedc7e6158f89fd2f25ed2',new_native_Train=False,native_recognition_not_yet_executed=True,scientific_verdict=None))
 state('analysis_completed_no_new_native_Train')
except BaseException as e:
 write(c/'analysis-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),original_Train_outcome_unchanged=True,scientific_verdict=None));raise
