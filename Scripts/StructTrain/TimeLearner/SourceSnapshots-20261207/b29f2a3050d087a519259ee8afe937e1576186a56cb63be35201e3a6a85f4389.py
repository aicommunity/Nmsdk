import subprocess,json
from pathlib import Path
t=Path(r'C:/Users/BAKHSH~1/AppData/Local/Temp');r=t/'data-sdk-budget16-controls-import-a1.git';subprocess.run(['git','init','--bare','-q',str(r)],check=True)
with (t/'data-sdk-budget16-controls-a1.pack').open('rb') as f:subprocess.run(['git','--git-dir',str(r),'index-pack','--stdin'],stdin=f,check=True,stdout=subprocess.PIPE)
c='65754f1e460a95abf73075e0620e1ec2ba99461e';prefix='Docs/StructTrain/TimeLearner/ValidationPlans/M40DataSdkBudget16TrainA1-20261113';names=subprocess.check_output(['git','--git-dir',str(r),'ls-tree','-r','--name-only','-z',c,'--',prefix+'/']).decode().split(chr(0));p=subprocess.Popen(['git','--git-dir',str(r),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE);n=0
try:
 for name in filter(None,names):
  assert name.startswith(prefix+'/')
  p.stdin.write((c+':'+name+chr(10)).encode());p.stdin.flush();h=p.stdout.readline().split();assert len(h)==3 and h[1]==b'blob';raw=p.stdout.read(int(h[2]));assert p.stdout.read(1)==bytes([10]);out=Path('E:/Science-Repo/nmsdk-composite-recovery')/name;out.parent.mkdir(parents=True,exist_ok=True)
  with out.open('xb') as f:f.write(raw)
  n+=1
finally:
 p.stdin.close();p.stdout.close();assert p.wait()==0
print(json.dumps({'producer':c,'raw_files_imported':n,'opaque_bytes_preserved':True}))
