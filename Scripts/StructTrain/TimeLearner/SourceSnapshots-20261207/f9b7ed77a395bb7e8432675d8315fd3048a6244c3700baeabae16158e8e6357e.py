from pathlib import Path
import os,json,collections
D=Path('E:/Science-Repo/TimeLearner-Documents');T=Path(os.environ['TEMP']);rows=[]
for base,ds,fs in os.walk(D):
 if '_Maintenance' in Path(base).parts:ds[:]=[];continue
 for n in fs:
  if not n.endswith('.json'):continue
  p=Path(base)/n;s=p.stat().st_size
  if s>2*1024**2:continue
  try:x=json.loads(p.read_bytes())
  except(ValueError,UnicodeDecodeError):continue
  if isinstance(x,dict)and x.get('kind')=='compact_native_primary'and isinstance(x.get('members'),dict):rows.append(dict(path=str(p),members=len(x['members']),archive_sha256=x.get('archive_sha256'),archive_bytes=x.get('archive_bytes')))
(T/'tl-documents-all-compact-manifests-20261206.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
print('manifests',len(rows),'non_bundle',len([x for x in rows if Path(x['path']).name!='bundle.json']))
print(json.dumps([dict(path=x['path'],members=x['members'],archive_MiB=round(x['archive_bytes']/1024**2,1))for x in rows if any(t in x['path']for t in('cap8-recognition','cap24-short','branch-count-predecessor'))],ensure_ascii=False))
