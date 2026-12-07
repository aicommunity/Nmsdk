from tl_data4_ops_20261206 import *
O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/publish-result-data-acceptance-a1';w=r'''
from pathlib import Path
import sys,json,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');S=B/'maintenance/Data4Consolidation-20261207-a1';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner import external_archive as ar
sources={'coverage':S/'final-source-coverage-a1','first_physical_footprint':S/'final-global-physical-footprint-a1','closed_host_statistics':S/'closed-host-archive-statistics-a2'}
assert all(inspect(p/'contained')['all_processes_closed']and(p/'result.json').is_file()and not(p/'failure.json').exists()for p in sources.values())
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Data4-publish-result-data-acceptance-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='write')]+[dict(path=str(p),access='read')for p in sources.values()],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=32*1024**2))
try:
 c=json.loads((sources['coverage']/'result.json').read_bytes());assert c['result_data_coverage_complete']and not c['missing'];refs={k:ar.store(p/'result.json',AR)for k,p in sources.items()}
 record=dict(kind='TimeLearner_Data4_result_data_acceptance',schema_version=1,declared_result_coverage_complete=True,source_records=refs,scope=c['scope'],scientific_verdict=None,additional_replay_runtimes_have_separate_acceptance=True,old_git_commits_rewritten=False,original_source_files_deleted=0)
 write_json_record(O/'catalogue.json',record,output_root=O);ref=ar.store(O/'catalogue.json',AR);target=AR/'maintenance/2026-12-07/result-data-acceptance-a1.json'
 with target.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 assert ar._sha(target)==ref['sha256'];write_json_record(O/'result.json',dict(catalogue=ref,named_catalogue=str(target),source_records=refs),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:reg.release(lease['token'],note='All declared closed-result coverage and recovery evidence retained centrally; no new scientific verdict')
''';x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(dict(output=O))+'\n'+w,'Data4-result-data-acceptance-publication',memory=512*1024**2,wall=3600);save('tl-data4-result-data-acceptance-publication-launch-20261207.json',x);print(json.dumps(x))
