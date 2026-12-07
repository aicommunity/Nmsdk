from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('11','/home/user/timelearner-refactor','Elder-additional-storage-eight-fresh-native-preflights-20261130-r2'),('4','/home/user/Nmsdk-experiments','Win8-ClassicRs-COn-cold-independent-full-audit4-20261130')]
s=r'''from pathlib import Path
import json,shutil,datetime
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_bytes=shutil.disk_usage(B).free)
for name in ['terminal.json','failure.json','progress.json','restoration.json','restoration-primary.json']:
 f=O/name
 if f.is_file():out[name]=json.loads(f.read_bytes())
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,j+'-progress-and-evidence',ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):j for ip,b,j in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:5200])
  except Exception as e:print(fs[f],repr(e))
s2="from pathlib import Path\nimport shutil,json\nprint(json.dumps(dict(free_bytes=shutil.disk_usage('/media/user/Data/TimeLearnerRefactor').free)))\n";print('M40',remote('M40-before-fresh-profile-import-disk-admission','17',s2))
