from pathlib import Path
import json,os,sys,subprocess
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');J='Jump12-physical-before-history-native10-20261202-r3';O=B/'readbacks'/J;out={}
for n in ['failure.json','reservation.json','snapshot/configure-result.json','snapshot/syntax-readback.json','snapshot/compile-result.json','snapshot/terminal.json']:
 f=O/n
 if f.exists():
  x=json.loads(f.read_bytes());out[n]={k:v for k,v in x.items()if k not in ('resources','traceback')}
out['syntax_results']={p.name:json.loads(p.read_bytes())for p in(O/'snapshot').glob('syntax-*-result.json')}
out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+J,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
for n in ['snapshot/configure.log','snapshot/compile.log']:
 f=O/n
 if f.exists():out[n]=f.read_bytes()[-800:].decode(errors='replace')
prior=B/'readbacks/Jump12-physical-before-history-native10-20261202-r2';out['prior_failure']=json.loads((prior/'failure.json').read_bytes())if(prior/'failure.json').exists()else None
if out['prior_failure']is not None:out['prior_failure'].pop('traceback',None)
print(json.dumps(out))
'''
r=remote('physical-snapshot-r3-syntax-and-build','12',s,timeout=45);(T/'tl-physical-snapshot-r3-syntax-and-build-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
