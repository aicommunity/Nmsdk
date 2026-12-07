from tl_remote_api_20261130 import *
import concurrent.futures
s17=r'''from pathlib import Path
import json,shutil
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/rs-baseline-short-reset-target-last-m40-20261130';print(json.dumps(dict(free_GiB=shutil.disk_usage(B).free/1024**3,status={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()})))
'''
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Win8-all33-temporal-report-source-links-fixed4-20261130');v={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()};v['compression_files']=[dict(name=p.name,bytes=p.stat().st_size)for p in(O/'bundle').glob('*')];print(json.dumps(v))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,'source-links-storage-check17','17',s17):'17',pool.submit(remote,'source-links-publication-check4','4',s4):'4'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:3300])
  except Exception as e:print(fs[f],repr(e))
