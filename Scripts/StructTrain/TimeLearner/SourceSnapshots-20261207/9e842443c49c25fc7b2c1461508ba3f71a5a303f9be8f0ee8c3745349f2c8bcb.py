from tl_remote_api_20261130 import *
import concurrent.futures
pairs=[('4','/home/user/Nmsdk-experiments/readbacks/M40-three-GenNs-search-policies-independent-replay4-20261130'),('17','/media/user/Data/TimeLearnerRefactor/readbacks/M40-GenNs-upper-counts-primary-20261130'),('12','/home/user/Nmsdk-experiments/readbacks/Jump12-ClassicNs-pair-Soma-LT-report-20261130')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,'final-artifact-check-'+ip,ip,"from pathlib import Path\nimport json\nO=Path("+repr(p)+")\nprint(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).exists()}))\n"):ip for ip,p in pairs}
 for f in concurrent.futures.as_completed(fs):
  r=f.result();print(fs[f],{k:dict(execution=v.get('execution'),reason=v.get('reason'),receipt_kind=v.get('receipt',{}).get('kind'),catalogue=v.get('catalogue'))for k,v in r.items()})
