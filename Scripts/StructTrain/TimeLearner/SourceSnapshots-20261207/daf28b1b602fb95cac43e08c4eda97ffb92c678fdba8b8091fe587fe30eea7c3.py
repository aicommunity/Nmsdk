from pathlib import Path
import base64,hashlib,json
p=Path('C:/Projects/TimeLearnerWorker/publications/windows-terminal-data8-negative-primary-a1');r=json.loads((p/'collection-result.json').read_bytes());assert r['packed']
data={}
for key in ('archive','manifest'):
 f=Path(r[key]['path']);raw=f.read_bytes();assert len(raw)==r[key]['bytes'] and hashlib.sha256(raw).hexdigest()==r[key]['sha256'];data[key+'_base64']=base64.b64encode(raw).decode()
assert r['archive']['sha256']=='0aa34992d887dadd325ea15703982c96dc2f8ad309883161c97c9ab73cb1b33d' and r['manifest']['sha256']=='d9f171c4458aba641fcc585d3e735cbfe267878b317b4e68ca3fb7da1bbf3883'
print(json.dumps(dict(record=r,**data)))
