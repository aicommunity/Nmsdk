from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');O=B/'jobs/classic-nsgen-cap32-win14-fourth-analysis-primary-20261130';a=json.loads((O/'fourth-history-result.json').read_bytes());rows=[]
for r in a['cases']:
 rows.append(dict(tick=r['tick'],reset_policy=r['reset_policy'],comparable=r['prefix_comparability_verified'],counts=r['observed_counts'],probe=r['observed_probe'],positive_control=r['observed_final_positive_control'],prefix=r['probe_prefix']))
print(json.dumps(dict(cases=rows,terminal=json.loads((B/'controls'/O.name/'terminal.json').read_bytes()))))
'''
r=remote('Win14-fourth-all14-scientific-results','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe');print(json.dumps([dict(tick=x['tick'],policy=x['reset_policy'],probe=x['probe'].get('classification'),positive=x['positive_control'].get('classification'),counts={k:x['counts'][k]for k in ['TP','FP','FN','TN']})for x in r['cases']]))
