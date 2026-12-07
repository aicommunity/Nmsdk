from pathlib import Path
import json,os
T=Path(os.environ['TEMP']).resolve();v=json.loads((T/'tl-geometry8-final-science-and-snapshot-build-20261202.json').read_bytes())['scientific_result']
for row in v['results']:
 print('profile keys',list(row))
 for k,x in row.items():
  if isinstance(x,dict):print(k,{n:y for n,y in x.items()if n not in ['trials','observations','source_model_data','results']})
  elif isinstance(x,list):print(k,'length',len(x))
  else:print(k,x)
