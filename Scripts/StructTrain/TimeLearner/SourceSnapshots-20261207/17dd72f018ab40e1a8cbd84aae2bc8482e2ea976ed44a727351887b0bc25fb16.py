from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json,sys,shutil
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/generated-catalogue-capture-20261130';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.external_archive import resolve
arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');ns=['Jump12-GenNs-pair-original-Train-and-actual-Test-primary-20261130.json','Jump12-Pulse0d-SDK-and-actual-loaded-runtime-primary-20261130.json','Jump12-ClassicNs-pair-Soma-LT-report-20261130.json'];out=[]
for n in ns:
 p=arc/'experiments/2026-11-30'/n;q=json.loads(p.read_bytes());bundle=json.loads(resolve(q['bundle'],arc).read_bytes());out.append(dict(name=n,catalogue=q,bundle_keys=list(bundle),bundle_excerpt={k:v for k,v in bundle.items()if k not in('files','primary')},files_excerpt=(bundle.get('files',[])[:3]if isinstance(bundle.get('files'),list)else str(bundle.get('files'))[:1500])))
print(json.dumps(dict(catalogues=out,free=shutil.disk_usage(B).free)))
'''
s17=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/Ctrim-four-native-preflights-M40-20261130-r2';out={}
for n in ['terminal.json','failure.json','declaration-tests-result.json']:
 if(O/n).exists():out[n]=json.loads((O/n).read_bytes())
out['journal']=subprocess.run(['journalctl','--user','-u','timelearner-Ctrim-four-native-preflights-M40-20261130-r2.service','-n','12','--no-pager','-o','cat'],capture_output=True,text=True).stdout;print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Jump12-catalogue-layout4','4',s4,timeout=60):'4',e.submit(remote,'Ctrim-native-preflight-r2-status','17',s17):'17'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result()))
  except BaseException as ex:print(fs[f],str(ex))
