import sys,os
sys.path.insert(0,os.environ['TEMP'])
from tl_data4_ops_20261206 import *
p4=json.loads((T/'tl-data4-completed-host-4-retained-runtime-20261207-published-batches-20261206.json').read_bytes())['batches'][0]['catalogue'];e4=json.loads((T/'tl-data4-extra-real-restoration-evidence-publication-20261207.json').read_bytes())['catalogue'];O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/catalogue-additional-replay-runtimes-a1';cfg=dict(output=O,publication4=p4,restoration_batch4=e4)
w=r'''
from pathlib import Path
import sys,json,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');S=B/'maintenance/Data4Consolidation-20261207-a1';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner import external_archive as ar
sources=[S/n for n in('publish-delegated-Elder-runtime-a1','publish-M40-home-runtime-a1','restore-all-Elder-runtimes-a1','restore-all-M40-home-runtimes-a1','retire-delegated-runtime-cache-a1','retire-M40-home-runtime-cache-a1')];assert all(inspect(p/'contained')['all_processes_closed']and(p/'result.json').is_file()and not(p/'failure.json').exists()for p in sources)
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Data4-additional-replay-runtimes-catalogue-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='write')]+[dict(path=str(p),access='read')for p in sources],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
try:
 extra=json.loads(ar.resolve(CFG['restoration_batch4'],AR).read_bytes());r4=next(r['reference']for r in extra['source_objects']if r['relative_path']=='restore-retained-runtime4-a1/result.json');entries=[]
 refs=[('4',CFG['publication4'],'payload/',r4,None),('11',json.loads((S/'publish-delegated-Elder-runtime-a1/catalogue-reference.json').read_bytes()),'workspace/payload/',ar.store(S/'restore-all-Elder-runtimes-a1/result.json',AR),ar.store(S/'retire-delegated-runtime-cache-a1/result.json',AR)),('17',json.loads((S/'publish-M40-home-runtime-a1/catalogue-reference.json').read_bytes()),'payload/',ar.store(S/'restore-all-M40-home-runtimes-a1/result.json',AR),ar.store(S/'retire-M40-home-runtime-cache-a1/result.json',AR))]
 for host,ref,prefix,restore_ref,retire_ref in refs:
  pub=json.loads(ar.resolve(ref,AR).read_bytes());assert pub['all_destinations_verified'];objects={r['relative_path']:r['reference']for r in pub['source_objects']};files={n:objects[prefix+n]for n in('result.json','bundle/bundle.json','bundle/primary.tar.xz')};meta=json.loads(ar.resolve(files['result.json'],AR).read_bytes());idx=json.loads(ar.resolve(files['bundle/bundle.json'],AR).read_bytes());assert idx['archive_sha256']==files['bundle/primary.tar.xz']['sha256']and idx['archive_bytes']==files['bundle/primary.tar.xz']['bytes'];rest=json.loads(ar.resolve(restore_ref,AR).read_bytes());assert rest['restoration']['archive_members_verified']==len(idx['members'])
  mode_path='workspace/source-file-modes.json'if host=='11'else'source-file-modes.json';entries.append(dict(data_source_host=host,publication=ref,package_files=files,file_modes_reference=objects.get(mode_path),runtime_roots=len(meta['source_roots']),files=len(idx['members']),expanded_bytes=idx['expanded_bytes'],compressed_bytes=idx['archive_bytes'],all_member_streams_verified=True,complete_materialized_restoration_verified=True,restoration_receipt=restore_ref,own_staging_retirement_receipt=retire_ref,source_files_deleted=0,restore_reader='tree_primary_bundle.restore',native_execution_repeated=False))
 record=dict(kind='TimeLearner_Data4_additional_replay_runtime_catalogue',schema_version=1,entries=entries,total_runtime_roots=sum(e['runtime_roots']for e in entries),total_files=sum(e['files']for e in entries),total_expanded_bytes=sum(e['expanded_bytes']for e in entries),total_compressed_bytes=sum(e['compressed_bytes']for e in entries),existing_working_Data4_runtime_directories_not_copied=294,source_files_deleted=0,scientific_verdict=None)
 assert record['total_runtime_roots']==537 and record['total_files']==4651
 write_json_record(O/'catalogue.json',record,output_root=O);ref=ar.store(O/'catalogue.json',AR);target=AR/'maintenance/2026-12-07/additional-replay-runtimes-a1.json'
 with target.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 assert ar._sha(target)==ref['sha256'];write_json_record(O/'result.json',dict(catalogue=ref,named_catalogue=str(target),total_runtime_roots=record['total_runtime_roots'],total_files=record['total_files'],all_restored=True),output_root=O);print(json.dumps(dict(completed=True,catalogue=ref)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:reg.release(lease['token'],note='All 537 additional replay runtime roots published and fully restored; only owned test/staging caches retired')
''';x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-additional-replay-runtime-catalogue',memory=512*1024**2,wall=3600);save('tl-data4-additional-replay-runtime-catalogue-launch-20261207.json',x);print(json.dumps(x))
