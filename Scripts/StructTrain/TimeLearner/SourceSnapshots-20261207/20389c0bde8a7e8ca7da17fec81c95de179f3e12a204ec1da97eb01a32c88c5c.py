from pathlib import Path
import base64,hashlib,json
p=Path('C:/Projects/TimeLearnerWorker/publications/windows-terminal-data8-positive-primary-a4');r=json.loads((p/'collection-result.json').read_bytes());assert r['packed']
data={}
for key in ('archive','manifest'):
 f=Path(r[key]['path']);raw=f.read_bytes();assert len(raw)==r[key]['bytes'] and hashlib.sha256(raw).hexdigest()==r[key]['sha256'];data[key+'_base64']=base64.b64encode(raw).decode()
assert r['archive']['sha256']=='cbca7f6f4fd83813dfa1fc7b8fdb265f18ac7303aff0569871557886b0c89663' and r['manifest']['sha256']=='86aec500606c2c988c55dc8ee5e3320fa1ef7c9f5a3a09100559d9b8d8490a59'
print(json.dumps(dict(record=r,**data)))
