from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('4','/home/user/Nmsdk-experiments','Worker4-L8-independent-complete-primary-and24-reader-20261203-r1','python3','readbacks'),('14','C:/Projects/TimeLearnerWorker','win14-inhibition-retained-scientific-primary-20261203-r3','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8','jobs'),('8','D:/Projects/TimeLearnerWorker','win8-inhibition-retained-scientific-primary-20261203-r3','C:/Python313/python.exe -X utf8','jobs')]
s='''from pathlib import Path
import json
B=Path(BASE);j=JOB;R=B/AREA/j;r={}
for P in (R,B/'controls'/(j+'-prepare')):
 for n in ('failure.json','terminal.json','bootstrap-failure.json','progress.json','prepared-archive.json'):
  p=P/n
  if p.exists():r[str(p)]=json.loads(p.read_bytes())
if R.exists():r['top_files']=[p.name for p in R.iterdir()][:30]
print(json.dumps(r))
'''
def one(c):
 ip,b,j,py,area=c;r=remote('accepted-indreader-or-primary-'+ip,ip,s.replace('BASE',repr(b)).replace('JOB',repr(j)).replace('AREA',repr(area)),py=py);(T/('tl-accepted-indreader-or-primary-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8')
 return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6000])
  except Exception as e:print(repr(e))
