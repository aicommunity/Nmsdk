from pathlib import Path
import base64,hashlib,json
p=Path('C:/Projects/TimeLearnerWorker/publications/windows-terminal-data8-negative-primary-a3');r=json.loads((p/'collection-result.json').read_bytes());assert r['packed']
data={}
for key in ('archive','manifest'):
 f=Path(r[key]['path']);raw=f.read_bytes();assert len(raw)==r[key]['bytes'] and hashlib.sha256(raw).hexdigest()==r[key]['sha256'];data[key+'_base64']=base64.b64encode(raw).decode()
assert r['archive']['sha256']=='e3da0bf07656f5e4cf372c6c60a0e4aca98eef3a07ac344db74d4cf90ab61b37' and r['manifest']['sha256']=='57b67f728efec7ee99827498f54b7ad8b9f849a38160237f34ba9b543b4b1347'
print(json.dumps(dict(record=r,**data)))
