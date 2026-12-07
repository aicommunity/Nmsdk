import subprocess,hashlib
from pathlib import Path
root=Path('E:/Science-Repo/nmsdk-composite-recovery');bare=Path(r'C:/Users/BAKHSH~1/AppData/Local/Temp/finalization-data52-primary-import-a1.git');prefix='Reports/StructTrain/TimeLearner/FinalizationData52Original-M40-20261112';files=['.gitattributes','README.ru.md','primary.tar.xz','bundle.json','collection-proof.json','collection-terminal.json','controller-result.json','closure-and-reservation.json'];a=subprocess.Popen(['git','--git-dir',str(bare),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE);b=subprocess.Popen(['git','-C',str(root),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
def blob(p,ref):
 p.stdin.write((ref+chr(10)).encode());p.stdin.flush();h=p.stdout.readline().split();assert len(h)==3 and h[1]==b'blob';v=p.stdout.read(int(h[2]));assert p.stdout.read(1)==bytes([10]);return v
try:
 for n in files:
  x=blob(a,'3fd63bc9100abd9c2ad2a537e6c4b2afa6b52777:'+prefix+'/'+n);y=blob(b,':'+prefix+'/'+n);assert x==y,n
finally:
 for p in [a,b]:p.stdin.close();p.stdout.close();assert p.wait()==0
print('8 original producer Git blobs equal staged bytes, including XZ and opaque identity metadata')
