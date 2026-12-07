from pathlib import Path
import os,json
s=json.loads((Path(os.environ['TEMP'])/'tl-ClassicNs-short16-closed-source-and-archive-admission-20261203.json').read_bytes())
for r in s['terminal']['cases'][:2]:print(json.dumps({'case_id':r['case_id'],'design':r['design'],'timing_target':[t for t in r['timing']['trials']if t['label']=='target']},ensure_ascii=False))
