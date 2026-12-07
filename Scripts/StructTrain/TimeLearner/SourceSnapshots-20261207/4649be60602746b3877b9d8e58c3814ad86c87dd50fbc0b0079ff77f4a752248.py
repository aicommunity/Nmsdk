from pathlib import Path
import sys,os,json,hashlib,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.prepared_physical_export import run
from Scripts.StructTrain.TimeLearner.contained_process import inspect
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
 CC=Path(q['controls']);assert file_record(CC/'specification.json')==q['specification']
 assert __import__('subprocess').check_output(['git','-C',str(CC),'rev-parse','HEAD'],text=True).strip()==q['controls_commit']
 write_json_record(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']),output_root=O)
 run(CC)
 target=Path(json.loads((CC/'specification.json').read_bytes())['output'])
 result=json.loads((target/'terminal.json').read_bytes())
 assert result['physical_roundtrip_verified'] and inspect(target/'process/contained')['all_processes_closed']
 write_json_record(O/'terminal.json',dict(execution='completed',validity='valid_native_import_only',native_terminal=file_record(target/'terminal.json'),source_Train_not_repeated=True,source_OOM_and_incomplete_capture_preserved=True,scientific_verdict=None),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True),output_root=O);raise
