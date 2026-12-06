"""Private Windows byte-lock fixture; never use a production lock or model."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
p=argparse.ArgumentParser();p.add_argument('--lock',type=Path,required=True);a=p.parse_args()
assert a.lock.resolve().is_relative_to(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\node-reservation278-source-checks-01'))
try:
    with exclusive_dispatch(a.lock):print(json.dumps(dict(acquired=True,models_executed=False)))
except OSError as error:
    if error.errno!=13:raise
    print(json.dumps(dict(acquired=False,models_executed=False)));raise SystemExit(3)
