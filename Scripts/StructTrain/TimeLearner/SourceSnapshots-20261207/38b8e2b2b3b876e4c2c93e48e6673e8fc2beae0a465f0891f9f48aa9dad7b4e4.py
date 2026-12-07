from pathlib import Path
import base64,hashlib,json
op=Path('C:/Projects/TimeLearnerWorker/archives/physical-projection-bb34');record=json.loads((op/'record.json').read_bytes());r=dict(record=record,files={})
for key,name in [('primary','primary.tar.xz'),('bundle','bundle.json')]:
 p=op/'package'/name;raw=p.read_bytes();assert len(raw)<1024**2;r['files'][key]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
assert r['files']['primary']['sha256']==record['archive_sha256']and r['files']['bundle']['sha256']==record['bundle_sha256']
print(json.dumps(r))
