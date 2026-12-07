import sys,json,importlib.util
from pathlib import Path
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
import Scripts.StructTrain.TimeLearner
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.profile_cold_scientific',C/'controller.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
A=Path(q['base'])/'readbacks'/(q['job_id']+'-closed-read-admission');assert not A.exists();A.mkdir();pool=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3')
lease=pool.reserve(q['job_id']+'-closed-read-admission',[dict(path=str(C),access='read'),dict(path=str(A),access='write')],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=1024**2))
try:
 original=q['closed_snapshot_read_admission'];S=Path(original['source_case']);assert inspect(S/'process/contained')['all_processes_closed']is True
 snapshots,reads=module.closed_physical_snapshots(S/'native');assert len(snapshots)==1 and snapshots[0]['file']==original['physical_DATA'] and len([r for r in reads if r.get('strict_capture_complete')])==2
 write_json_record(A/'terminal.json',dict(execution='completed',source_case=str(S),actual_closed_physical_DATA=original['physical_DATA'],strict_reads=reads,source_Train_repeated=False,new_Native_calls=0),output_root=A)
finally:pool.release(lease['token'],note='Actual closed source strict reads admitted; original Train not repeated.')
module.run(C/'request.json')
