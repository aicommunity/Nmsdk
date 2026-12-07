from pathlib import Path
import sys,json,hashlib
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'];sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.owned_python_job import run
raise SystemExit(run(C/'owned-request.json'))
