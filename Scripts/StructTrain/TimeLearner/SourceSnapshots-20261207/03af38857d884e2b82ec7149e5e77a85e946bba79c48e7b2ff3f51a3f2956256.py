from tl_remote_api_20261130 import *
v=json.loads(json.loads((T/'tl-cycle-late-status-14-20261130.json').read_bytes())['stdout']);t=v['classic-gen-ns32-pulse-dependence14-20261130']['terminal.json'];print('terminal keys',t.keys());print('third pulse',json.dumps(t['third_pulse'])[:8000]);p=T/'tl-cycle-Classic-cap32-actual-timing-20261130.py';a=ast.parse(p.read_text('utf8'));x=next(n for n in a.body if isinstance(n,ast.Assign)and any(isinstance(y,ast.Name)and y.id=='s'for y in n.targets));print('stored next_source keys',v['next_source'].keys())
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/Gen-Ns-fixed-rejected-geometry-upper-counts-M40-20261130-r2';R=O/'classic-Ns64';r={}
for p in [R/'run-manifest.json',R/'native/execution.json',R/'native/stderr.log',R/'process/result.json']:
 if p.exists():
  try:r[str(p.relative_to(O))]=json.loads(p.read_bytes())
  except ValueError:r[str(p.relative_to(O))]=p.read_text(errors='replace')[-2500:]
print(json.dumps(r))
'''
r=remote('M40-upper-count64-source-failure','17',s);print('64',json.dumps(r)[:13000])
