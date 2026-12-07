import hashlib,json,subprocess
from pathlib import Path
base=Path('Docs/StructTrain/TimeLearner/ValidationPlans/ElderSharedExportBoundarySdkA2-20261112/failed-finalization-readback')
rows=json.loads((base/'readback-integrity.json').read_text(encoding='utf-8-sig'))
p=subprocess.Popen(['git','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
try:
 for name,expected in rows.items():
  path=(base/name).as_posix();p.stdin.write((':'+path+'\n').encode());p.stdin.flush();head=p.stdout.readline().split();assert len(head)==3 and head[1]==b'blob',path
  raw=p.stdout.read(int(head[2]));assert p.stdout.read(1)==b'\n'
  assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'],path
finally:
 p.stdin.close();p.stdout.close();assert p.wait()==0
print(str(len(rows))+' staged primary receipts byte-exact')
