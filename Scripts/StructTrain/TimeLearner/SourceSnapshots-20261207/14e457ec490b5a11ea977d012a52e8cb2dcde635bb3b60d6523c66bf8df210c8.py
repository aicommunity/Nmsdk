import subprocess,json,hashlib
from pathlib import Path
t=Path(r'C:/Users/BAKHSH~1/AppData/Local/Temp');r=t/'elder-finalization-data52-bundle-controls-import-a1.git';subprocess.run(['git','init','--bare','-q',str(r)],check=True)
with (t/'elder-finalization-data52-bundle-controls-a1.pack').open('rb') as f:subprocess.run(['git','--git-dir',str(r),'index-pack','--stdin'],stdin=f,check=True,stdout=subprocess.PIPE)
commit='33143bba6bea11e73fe68b29b66f9669371cb60e';prefix='Docs/StructTrain/TimeLearner/ValidationPlans/ElderFinalizationData52PrimaryA1-20261113';out=Path('E:/Science-Repo/nmsdk-composite-recovery')/prefix;out.mkdir(parents=True,exist_ok=True);p=subprocess.Popen(['git','--git-dir',str(r),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE);records={}
try:
 for n in ['.gitattributes','manifest.json','request.json']:
  p.stdin.write((commit+':'+prefix+'/'+n+chr(10)).encode());p.stdin.flush();h=p.stdout.readline().split();assert len(h)==3 and h[1]==b'blob';raw=p.stdout.read(int(h[2]));assert p.stdout.read(1)==bytes([10]);target=out/n
  with target.open('xb') as f:f.write(raw)
  records[n]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
finally:
 p.stdin.close();p.stdout.close();assert p.wait()==0
print(json.dumps({'producer':commit,'files':records}))
