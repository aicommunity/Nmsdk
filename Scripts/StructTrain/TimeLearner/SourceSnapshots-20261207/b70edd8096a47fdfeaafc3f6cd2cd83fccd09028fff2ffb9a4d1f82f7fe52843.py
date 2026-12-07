from pathlib import Path
import os,json,ast
T=Path(os.environ['TEMP']).resolve();D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');p=D/'Core12GalleryDeclaration-20261203.json';d=json.loads(p.read_bytes());pub=json.loads((T/'tl-core12-gen4-cache-publication-current-20261203.json').read_bytes());assert pub['terminal.json']['execution']=='completed' and pub['original_identity_live']is False
for result in pub['terminal.json']['cases']:
 row=next(r for r in d['cases']if r['case_id']==result['case_id']);row['state']='published_QA_pending';row['cache_publication']=result
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
p=T/'tl-advance-core12-galleries-20261203.py';s=p.read_text('utf8');s=s.replace("sum(r['state']=='rendered_awaiting_cache_publication'for r in d['cases'])","sum(r.get('actual_readback',{}).get('terminal.json',{}).get('execution')=='completed'for r in d['cases'])");ast.parse(s);p.write_text(s,'utf8')
