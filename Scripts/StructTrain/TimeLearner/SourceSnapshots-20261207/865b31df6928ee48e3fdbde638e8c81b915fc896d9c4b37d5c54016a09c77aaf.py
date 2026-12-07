from pathlib import Path
import os,json
T=Path(os.environ['TEMP'])
for ip in ['12','17']:
 r=json.loads(json.loads((T/f'tl-cycle-COn-recognition-result-{ip}-20261130.json').read_bytes())['stdout']);v=r.get('result.json',{});print(ip,[dict(phase=x['phase'],counts=x.get('counts'),proposal={k:x.get('proposal',{}).get(k)for k in ['status','reason','threshold']})for x in v.get('phases',[])],r.get('terminal.json'))
