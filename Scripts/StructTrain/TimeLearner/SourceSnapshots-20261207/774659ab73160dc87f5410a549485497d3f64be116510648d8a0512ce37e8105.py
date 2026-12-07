from pathlib import Path
import json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-count-DATA-pipeline-win-a1'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
v={}
for name in ('windows-measured-count-stopped-baseline-k1','windows-measured-count-stopped-threshold-k1'):
 o=b/'jobs'/name;v[name]={}
 for rel in ('process-result.json','terminal.json','process/result.json','native/execution.json'):
  p=o/rel
  if p.exists():
   d=json.loads(p.read_bytes());v[name][rel]=dict(file=file_record(p),data={k:v for k,v in d.items()if k not in ('artifacts','loaded_process_files','analysis')})
print(json.dumps(v,allow_nan=False))
