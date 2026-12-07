from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
script="""from pathlib import Path
import sys,json
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
B=Path('/home/user/Nmsdk-experiments/readbacks');T=B/'Jump12-final-ClassicNs-Fast3-native-threshold-20261205-r1/terminal.json';P=B/'Jump12-final-ClassicNs-Fast3-DATA4-baseline8-20261205-r1/baseline/process/result.json'
p=json.loads(P.read_bytes());print(json.dumps(dict(terminal_record=file_record(T),baseline_process={k:v for k,v in p.items() if not isinstance(v,(list,dict))},model=json.loads(T.read_bytes())['model'],source_groups_closed=inspect(B/'Jump12-final-ClassicNs-Fast3-native-threshold-20261205-r1-native/process/contained')['all_processes_closed'])))
"""
v=remote('final-ClassicNsFast-confirmation-inputs','12',script);(T/'tl-final-ClassicNsFast-confirmation-inputs-20261205.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
