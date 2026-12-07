from tl_remote_api_20261130 import *
import concurrent.futures
pairs=[('4','/home/user/Nmsdk-experiments','Gen-Ns-fixed-geometry-eight-probes-analysis4-20261130'),('17','/media/user/Data/TimeLearnerRefactor','M40-ClassicNs-geometry2-full-primary-audit-20261130')]
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'active-analysis-check-'+ip,ip,"from pathlib import Path\nimport json\nO=Path("+repr(b+'/readbacks/'+j)+")\nprint(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).exists()}))\n"):ip for ip,b,j in pairs}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:8000])
