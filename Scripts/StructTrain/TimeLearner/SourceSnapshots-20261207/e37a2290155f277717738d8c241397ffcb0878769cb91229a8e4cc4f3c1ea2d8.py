from pathlib import Path
import json,os,collections
T=Path(os.environ['TEMP'])
for h in['8','14']:
 x=json.loads(json.loads((T/('tl-cleanup-Windows-'+h+'-data-cache-inventory-20261206.json')).read_bytes())['stdout']);groups=collections.Counter()
 for r in x['sizes']:
  groups[r['path'].split('/')[0].split('-')[0]]+=r['bytes']
 print(h,json.dumps(dict(totalsGiB={k:round(v/1024**3,3)for k,v in groups.items()},runtime_cache_GiB=round(sum(z['bytes']for r in x['runtimes']for z in r['caches'])/1024**3,3),build_names=[r['path']for r in x['sizes']if r['path'].startswith(('build-','bt-'))][:12]),ensure_ascii=False))
