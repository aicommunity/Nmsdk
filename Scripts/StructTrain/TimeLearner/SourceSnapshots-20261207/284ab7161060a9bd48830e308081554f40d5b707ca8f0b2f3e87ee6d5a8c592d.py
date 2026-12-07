import sys,os
sys.path.insert(0,os.environ['TEMP'])
from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/publish-final-consolidation-acceptance-a1';cfg=dict(output=O,maintained_scripts_commit='1d52086108c501f7689058d694346ab5ff52d0cc')
w=r'''
from pathlib import Path
import json,sys,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');S=B/'maintenance/Data4Consolidation-20261207-a1';F=S/'final-global-physical-footprint-a2';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner import external_archive as ar
end=time.monotonic()+21600
while not(inspect(F/'contained')['all_processes_closed']and(F/'result.json').is_file()):
 if(F/'failure.json').exists():raise RuntimeError('final_physical_measurement_failed')
 assert time.monotonic()<end,'final_physical_measurement_timeout';time.sleep(20)
assert not(F/'failure.json').exists()
sources=[F,S/'publish-result-data-acceptance-a1',S/'catalogue-additional-replay-runtimes-a1',S/'catalogue-complete-support-file-sets-a1'];assert all(inspect(p/'contained')['all_processes_closed']for p in sources)
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
while True:
 try:lease=reg.reserve('Data4-final-consolidation-acceptance-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')]+[dict(path=str(p),access='read')for p in sources],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=end:raise
  time.sleep(5)
try:
 footprint=json.loads((F/'result.json').read_bytes());assert footprint['all_hardlinked_inodes_counted_once'];assert sum(r['allocated_bytes']for r in footprint['roots'])==footprint['total_research_allocated_bytes']
 data_ref=json.loads((S/'publish-result-data-acceptance-a1/result.json').read_bytes())['catalogue'];runtime_ref=json.loads((S/'catalogue-additional-replay-runtimes-a1/result.json').read_bytes())['catalogue'];support_ref=json.loads((S/'catalogue-complete-support-file-sets-a1/result.json').read_bytes())['catalogue'];data=json.loads(ar.resolve(data_ref,AR).read_bytes());coverage=json.loads(ar.resolve(data['source_records']['coverage'],AR).read_bytes());stats=json.loads(ar.resolve(data['source_records']['closed_host_statistics'],AR).read_bytes());runtimes=json.loads(ar.resolve(runtime_ref,AR).read_bytes());support=json.loads(ar.resolve(support_ref,AR).read_bytes());assert data['declared_result_coverage_complete']and coverage['result_data_coverage_complete']and not coverage['missing'];assert runtimes['total_runtime_roots']==537 and runtimes['total_files']==4651 and all(e['complete_materialized_restoration_verified']for e in runtimes['entries']);assert all(e['restoration_verified']for e in support['entries'])
 record=dict(kind='TimeLearner_Data4_storage_consolidation_acceptance',schema_version=1,status='complete',scope='TimeLearner research result datasets and replay artifacts declared by the audited producer inventories; original working/compatibility copies retained',archive_root=str(AR),data_result_acceptance=data_ref,additional_replay_runtimes=runtime_ref,explicit_support_files=support_ref,final_physical_measurement_reference=ar.store(F/'result.json',AR),physical_footprint=footprint,archived_result_statistics=stats,historical_duplicate_allocated_bytes_reclaimed=646291107840,generated_Data4_staging_duplicate_allocated_bytes_retired=2127446016+7868416,original_experiment_sources_deleted=0,all_declared_result_sources_accounted_for=True,all_selected_replay_runtime_files_materialized_and_verified=True,old_git_commits_rewritten=False,submodule_gitlinks_changed=False,maintained_scripts_commit=CFG['maintained_scripts_commit'],per_operation_source_actor_in_contained_manifests=True,neuroModeler_native_experiments_started_for_this_task=0,scientific_verdict=None,recording_format_work=dict(lossless_historical_converter_available_and_tested=True,new_native_CPP_trace_writer_implemented=False,plan='Docs/StructTrain/TimeLearner/NeuroModelerRecordingReductionPlan-20261206.ru.md'),compatibility_originals_retained=['Old Data2 objects for immutable readers','Original closed experiment trees','Original replay runtimes','Current working SDK/source copies'])
 write_json_record(O/'catalogue.json',record,output_root=O);ref=ar.store(O/'catalogue.json',AR);target=AR/'maintenance/2026-12-07/consolidation-a1.json'
 with target.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 assert ar._sha(target)==ref['sha256'];write_json_record(O/'result.json',dict(status='complete',catalogue=ref,named_catalogue=str(target),research_allocated_bytes=footprint['total_research_allocated_bytes'],available_user_bytes=footprint['filesystem_after']['available_user_bytes']),output_root=O);print(json.dumps(dict(completed=True,catalogue=ref)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:reg.release(lease['token'],note='Final closed consolidation acceptance published with matching object/named bytes and measured physical inode accounting')
''';x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-final-consolidation-acceptance-publication',memory=512*1024**2,wall=28800);save('tl-data4-final-consolidation-acceptance-launch-20261207.json',x);print(json.dumps(x))
