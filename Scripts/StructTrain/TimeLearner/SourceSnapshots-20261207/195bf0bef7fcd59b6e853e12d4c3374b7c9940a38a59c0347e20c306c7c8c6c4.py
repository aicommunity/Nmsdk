from pathlib import Path
import json,os
T=Path(os.environ['TEMP']).resolve();v=json.loads((T/'tl-geometry8-final-science-and-snapshot-build-20261202.json').read_bytes())['scientific_result'];print('keys',list(v))
for name,x in v.items():
 if isinstance(x,list):
  print('list',name,'length',len(x))
  for y in x:
   print(json.dumps({k:z for k,z in y.items()if k not in ('trials','observations','source_model_data')}))
