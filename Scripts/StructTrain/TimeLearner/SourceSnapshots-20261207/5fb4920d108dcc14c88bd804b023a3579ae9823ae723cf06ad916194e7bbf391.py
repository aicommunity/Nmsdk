from pathlib import Path
import os,json,re
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';v=json.loads((T/'tl-closed-balanced-long16-current-20261202.json').read_bytes())
assert v['short_declared_pattern_hashes_and_protocol_match']is True
for name in ['BranchRsBalancedLong16Complete-20261202.json','BranchRsBalancedCadenceComparison-20261202.json']:
 p=D/name;d=json.loads(p.read_bytes());d['same_declared_pattern_hashes_and_protocol_verified']=True;d['matched_short_declaration']=v['short_declaration'];p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'BranchRsBalancedCadenceComparison-20261202.ru.md';text=p.read_text('utf8');text=re.sub(r'([А-Яа-яЁё])(\d)',r'\1 \2',text);text=re.sub(r'(\d)([А-Яа-яЁё])',r'\1 \2',text);p.write_text(text,'utf8')
assert all(abs((b['first_actual_input']-a['first_actual_input'])*2000-4001)<1e-8 for r in v['cases']for a,b in zip(r['timing']['trials'],r['timing']['trials'][1:]))
print('Matched source hashes and native4001-tick cadence verified for all sixteen pairs.')
