from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/fleet-workspace-466-20261130'));from Scripts.StructTrain.TimeLearner.runtime import file_record
O=B/'readbacks/Jump12-ClassicNs-baseline-geometry2-pair-full-audit-20261130';runtime=B/'requests/stockgen-ns-classic-baseline-jump12-20261130/runtime.json';proof=json.loads((O/'result.json').read_bytes());print(json.dumps(dict(proof=file_record(O/'result.json'),runtime=file_record(runtime),sdk='/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130',models=[dict(source_job=r['source_job'],model_revision=r['model_revision'],DATA=r['physical_DATA_projection']['output'])for r in proof['cases']])))
'''
v=remote('Jump12-same-runtime-actual-recognition-preparation-inputs','12',s);print(json.dumps(v))
