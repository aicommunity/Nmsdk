from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');p=B/'requests/stockgen-ns-classic-m40-20261130/original-job.json';j=json.loads(p.read_bytes());print(json.dumps(j));print('')
'''
# Keep SSH stdout a single JSON document.
s=s.replace(";print('')",'')
v=remote('M40-cold-Ctrim-source-wire','17',s);print(json.dumps(v)[:10000])
