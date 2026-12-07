from pathlib import Path
import hashlib,json,base64
p=Path('C:/Projects/TimeLearnerWorker/controls/windows-large-Branch-primary-after-eight-di44/package/primary.tar.xz');before=p.stat();assert before.st_size==91975704
with p.open('rb')as f:f.seek(79691776);raw=f.read(4194304)
after=p.stat();assert(before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns);print(json.dumps(dict(kind='timelearner_verified_archive_chunk',index=19,offset=79691776,full_bytes=91975704,full_sha256='6c7a50e0a3532dfaef46466af93877e8d2953712991722de16fc693a418472a3',sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())))
