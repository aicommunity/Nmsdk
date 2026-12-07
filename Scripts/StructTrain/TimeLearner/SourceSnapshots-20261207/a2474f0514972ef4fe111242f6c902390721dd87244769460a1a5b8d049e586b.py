from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('17','/media/user/Data/TimeLearnerRefactor','M40-additional-storage-profile-three-native-fixtures-20261130',False,'python3'),('4','/home/user/Nmsdk-experiments','ClassicRs-baseline-short-rotations0-2-independent-reader4-20261130',False,'python3'),('8','D:/Projects/TimeLearnerWorker','Win8-ClassicRs-COn-cold-full-primary-20261130',True,'C:/Python313/python.exe'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-rotation2-elder11-20261130-r2',False,'python3')]
s=r'''from pathlib import Path
import json,datetime
p=PAYLOAD;B=Path(p['base']);O=B/('jobs'if p['windows']else'readbacks')/p['job'];C=B/('controls'if p['windows']else'requests')/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for base,role in [(O,'output'),(C,'control')]:
 for name in ['terminal.json','failure.json','compile-result.json','link-result.json','progress.json']:
  f=base/name
  if f.is_file():out[role+'/'+name]=json.loads(f.read_bytes())
for n in ['compile.stderr','link.stderr']:
 f=O/n
 if f.is_file():out[n]=f.read_text(errors='replace')[-2200:]
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:
 fs={pool.submit(remote,j+'-first-result-followup',ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,windows=w))),py=py):j for ip,b,j,w,py in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6000])
  except Exception as e:print(fs[f],repr(e))
