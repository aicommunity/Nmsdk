from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
R=Path('/media/user/Data/TimeLearnerRefactor/readbacks/Gen-Ns-fixed-rejected-geometry-upper-counts-M40-20261130-r2/classic-Ns64');m=json.loads((R/'run-manifest.json').read_bytes());out=dict(manifest={k:v for k,v in m.items()if k not in ['analysis_code','source_closure','runtime','artifacts']},files=[str(p.relative_to(R))for p in R.iterdir()]);out['logs']={str(p.relative_to(R)):p.read_text(errors='replace')[-3500:]for p in R.rglob('*')if p.is_file()and any(x in p.name.lower()for x in ['stderr','stdout'])};print(json.dumps(out))
'''
r=remote('M40-Ns64-owned-process-outcome','17',s);print(json.dumps(r)[:15000])
