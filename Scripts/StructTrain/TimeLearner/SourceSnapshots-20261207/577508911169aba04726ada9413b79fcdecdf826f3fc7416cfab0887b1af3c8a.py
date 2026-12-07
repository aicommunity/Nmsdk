from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');J='Jump12-physical-before-history-native10-20261202-r4';O=B/'readbacks'/J;out={}
for n in ['failure.json','reservation.json','snapshot/configure-result.json','snapshot/syntax-readback.json','snapshot/compile-result.json','snapshot/terminal.json']:
 f=O/n
 if f.exists():
  x=json.loads(f.read_bytes());out[n]={k:v for k,v in x.items()if k not in ('resources','traceback')}
out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+J,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
for n in ['snapshot/compile.log']:
 f=O/n
 if f.exists():out[n]=f.read_bytes()[-800:].decode(errors='replace')
print(json.dumps(out))
'''
r=remote('physical-snapshot-r4-actual-syntax-and-build','12',s,timeout=45);(T/'tl-physical-snapshot-r4-actual-syntax-and-build-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
