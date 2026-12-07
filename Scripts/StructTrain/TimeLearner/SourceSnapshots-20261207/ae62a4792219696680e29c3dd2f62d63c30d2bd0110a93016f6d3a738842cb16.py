from pathlib import Path
import datetime,json,hashlib
roots=['//10.245.1.12/Nmsdk-StructTrainExpArchive','//10.245.1.17/Nmsdk-StructTrainExpArchive'];r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),roots=[])
for name in roots:
 p=Path(name)/'archive.root.json'
 try:
  raw=p.read_bytes();v=json.loads(raw);r['roots'].append(dict(path=name,readable=True,kind=v.get('kind'),authoritative_root=v.get('authoritative_root'),marker_sha256=hashlib.sha256(raw).hexdigest()))
 except Exception as e:r['roots'].append(dict(path=name,readable=False,error_type=type(e).__name__,reason=str(e)))
print(json.dumps(r))
