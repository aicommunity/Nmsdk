from pathlib import Path
import os,json
T=Path(os.environ['TEMP']).resolve();d=json.loads((T/'tl-M40-split-short16-archive-dispatch-20261202-r2.json').read_bytes());print(json.dumps(d['request'],ensure_ascii=False,indent=2)[:10000]);s=json.loads((T/'tl-ClassicNs-short16-closed-source-and-archive-admission-20261203.json').read_bytes());print('source_request_keys',list(s['source_request']));print('terminal_keys',list(s['terminal']))
