from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/Gen-Ns-fixed-Branch-geometry-upper-counts-M40-20261130';print(json.dumps(dict(terminal=json.loads((O/'terminal.json').read_bytes()),result=json.loads((O/'result.json').read_bytes()))))
'''
v=remote('M40-Branch-upper-counts-actual-result','17',s);print([(c['topology'],[(r['Ns'],r.get('global_diagnostic_maximum_by_channel'),r.get('original_native_refusal'))for r in c['rows']])for c in v['result']['cases']])
