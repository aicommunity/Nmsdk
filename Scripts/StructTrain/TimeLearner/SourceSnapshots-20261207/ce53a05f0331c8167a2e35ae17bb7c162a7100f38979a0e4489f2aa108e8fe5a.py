from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');q=json.loads((D/'CNsOriginalPairIndependentVisualAccepted-20261205.json').read_bytes())
refs=[q['reader'][k]for k in('catalogue','receipt_bundle','receipt_primary')]
sources=[c[k]for c in q['cases']for k in('original_catalogue','figure_catalogue')]
payload=dict(refs=refs,sources=sources,members=q['reader']['receipt_members'],expanded=q['reader']['receipt_expanded_bytes'])
s='''from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True;sys.path.insert(0,'/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.external_archive import resolve
A=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');q=PAYLOAD;rows=[]
def rec(p):
 h=hashlib.sha256();size=0
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024**2),b''):size+=len(b);h.update(b)
 return dict(path=str(p),size=size,sha256=h.hexdigest())
for r in q['refs']:
 p=resolve(r,A);v=rec(p);assert v['size']==r['bytes']and v['sha256']==r['sha256'];rows.append(v)
cat=json.loads(resolve(q['refs'][0],A).read_bytes());bundle=json.loads(resolve(q['refs'][1],A).read_bytes());assert len(bundle['members'])==q['members']==67 and bundle['expanded_bytes']==q['expanded']
control_bundles=[n for n in bundle['members']if n.endswith('.bundle')];failures=[n for n in bundle['members']if n.startswith('earlier/')and n.endswith('/failure.json')];assert len(control_bundles)==3 and len(failures)==2
for r in q['sources']:
 p=A/'experiments/2026-11-30'/Path(r['path']).name;v=rec(p);assert v['size']==r['size']and v['sha256']==r['sha256'];rows.append(v)
assert cat['all_original_Train_and_Test_audited']and cat['original_members_verified']==15981 and cat['complete_observations']==48 and cat['original_figures_verified']==304
print(json.dumps(dict(all_declared_refs_verified=True,files=rows,reader_receipt_members=67,control_Git_bundles=control_bundles,preserved_failure_members=failures,independent_reader_execution='completed',new_Native_calls=0)))
'''.replace('PAYLOAD',repr(payload))
r=remote('CNs-published-refs-final-M40-readback-20261205','17',s,timeout=55)
(T/'tl-CNs-published-refs-final-M40-readback-20261205.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(dict(all_declared_refs_verified=r['all_declared_refs_verified'],files=len(r['files']),control_Git_bundles=len(r['control_Git_bundles']),preserved_failures=len(r['preserved_failure_members']))))
