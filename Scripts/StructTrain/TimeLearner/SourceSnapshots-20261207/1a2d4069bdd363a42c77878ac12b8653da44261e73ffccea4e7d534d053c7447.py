from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import base64,hashlib,json
O=Path('/home/user/Nmsdk-experiments/readbacks/ClassicRs-short-matched-reset-pairs-Soma-LT-report4-20261130');rows=[];manifest=json.loads((O/'figures/manifest.json').read_bytes())
for case in ['baseline-continuous','baseline-reset','candidate-continuous','candidate-reset']:
 meta=json.loads((O/('LT-'+case+'.json')).read_bytes());row=next(r for r in meta['trials']if r['sample_id']=='phasea-row-0');view=next(v for v in row['views']if v['view']=='positive-lobe-detail-overview');png=next(n for n in view['files']if n.endswith('.png'));p=O/('LT-'+case)/row['folder']/png;raw=p.read_bytes();rows.append(dict(case=case+'-positive-LT',path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode('ascii')))
 record=next(r for r in manifest['figures']if r['sample_id']=='phasea-row-0'and r['id']==case+'-7');name=next(f['name']for f in record['positive_full_view']['files']if f['name'].endswith('.png'));p=O/'figures'/name;raw=p.read_bytes();rows.append(dict(case=case+'-Soma',path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode('ascii')))
print(json.dumps(dict(images=rows)))
'''
v=remote('Rs-short-pair-positive-and-Soma-QA-images4','4',s);D=T/'Rs-short-pair-selected-LT-QA-20261130';manifest=json.loads((D/'manifest.json').read_bytes())
for row in v['images']:
 raw=base64.b64decode(row.pop('base64'),validate=True);assert len(raw)==row['size']and hashlib.sha256(raw).hexdigest()==row['sha256'];p=D/(row['case']+'.png');assert not p.exists();p.write_bytes(raw);manifest['images'].append(dict(**row,local_path=str(p)))
(D/'manifest.json').write_text(json.dumps(manifest,indent=2)+chr(10),'utf8');print(json.dumps(dict(directory=str(D),images=len(manifest['images']))))
