from pathlib import Path
import sys,json,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.owned_python_job import run
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
if file_record(C/'worker.py')['sha256']!=q['worker_sha256']:raise ValueError('launch_four_archive_worker_changed')
code=run(C/'owned-request.json')
if code:raise SystemExit(code)
B=Path(q['base']);O=B/'readbacks'/(q['job_id']+'-publish');O.mkdir();pool=disk=lease=dl=None
try:
 source=B/'readbacks'/q['job_id'];proof=json.loads((source/'worker/terminal.json').read_bytes())
 if not proof['operation_passed']:raise ValueError('launch_four_primary_collection_not_passed')
 D=_data_root(q['data_root']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 lease=pool.reserve(q['job_id']+'-publish',[dict(path=str(v),access=a)for v,a in[(C,'read'),(source,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=4*1024**2))
 dl=disk.reserve(q['job_id']+'-publish',[dict(path=str(D/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=32*1024**2))
 pack=source/'worker/packed-primary';objects={n:store_data2(pack/n,D)for n in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=D)
 catalogue=dict(kind='timelearner_inhibition_launch_four_actual_regressions_complete_primary',schema_version=1,objects=objects,source_tool_commit=q['actor_commit'],original_validation=dict(executed_tests=4,failures=0,errors=0,skipped=0),original_closed_job='Elder-inhibition-launch-four-actual-regressions-20261203-r2',original_preparation_refusal_preserved='Elder-inhibition-launch-four-actual-regressions-20261203-r1',source_control_Git_bundles=2,collection_controller_terminal=file_record(source/'controller-result.json'),original_outcome_changed=False,new_Native_calls=0,new_tests_run=0,scientific_verdict=None)
 write_json_record(O/'catalogue.json',catalogue,output_root=O);ref=store_data2(O/'catalogue.json',D)
 write_json_record(O/'terminal.json',dict(execution='completed',validity='valid_primary_byte_and_group_closure',catalogue=ref,objects=objects,new_tests_run=0,new_Native_calls=0,scientific_verdict=None),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True),output_root=O);raise
finally:
 if dl is not None:disk.release(dl['token'],note='Four launch regressions primary publication ended')
 if lease is not None:pool.release(lease['token'],note='Four launch regressions primary publication ended; no tests repeated')
