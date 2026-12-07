from pathlib import Path
import os,json
T=Path(os.environ['TEMP']).resolve()
a=json.loads((T/'tl-user-plan-status-14-20261203.json').read_bytes())['win14-inhibition-classicrs-segei-complete-primary-20261203-r1']['terminal.json']
print(json.dumps(a,indent=2))
