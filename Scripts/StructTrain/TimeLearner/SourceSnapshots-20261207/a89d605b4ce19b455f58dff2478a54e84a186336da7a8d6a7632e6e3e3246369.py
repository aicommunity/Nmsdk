from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess,sqlite3,shutil,datetime
B=Path(CONFIG['base']);r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pools':{},'units':{},'disk':{}}
for p in B.glob('resource-reservations*.sqlite3'):
 c=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True);r['pools'][p.name]={'tables':c.execute("select name from sqlite_master where type='table'").fetchall()}
 for table in ('capacity','capacities','metadata'):
  try:r['pools'][p.name][table]=c.execute('select * from '+table).fetchall()
  except sqlite3.Error:pass
 c.close()
for j in CONFIG.get('jobs',[]):
 O=B/'readbacks'/j;v={}
 for n in ('terminal.json','failure.json','progress.json'):
  p=O/n
  if p.is_file():v[n]=json.loads(p.read_bytes())
 v['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState','-p','SubState'],text=True);r['units'][j]=v
for p in (B,Path('/mnt/disk2tb/Nmsdk-StructTrainExpData'),Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')):
 if p.is_dir():r['disk'][str(p)]=dict(free=shutil.disk_usage(p).free,device=p.stat().st_dev)
print(json.dumps(r))
'''
configs=[('12',dict(base='/home/user/Nmsdk-experiments',jobs=['Jump12-nine-closed-inhibition-recognition-primaries-20261203-r1','Jump12-BranchNs-Off-three-attempts-independent24-reader-20261203-r1'])),('17',dict(base='/media/user/Data/TimeLearnerRefactor',jobs=['M40-nine-Linux-inhibition-recognition-independent-reader-20261203-r1','M40-BranchNs-Off-three-attempts-complete-recognition-primary-20261203-r1'])),('11',dict(base='/home/user/timelearner-refactor',jobs=['Elder-inhibition-Branch-Off-Train-primaries-20261203-r1','Elder-inhibition-Classic-Off-Train-primaries-20261203-r1'])),('4',dict(base='/home/user/Nmsdk-experiments',jobs=['Worker4-ClassicNs-NextSeg-SegEI-Train-independent-reader-20261203-r1','Worker4-Classic-Preinh-Train-independent-reader-20261203-r1','Worker4-nine-Linux-recognition-independent192-gallery384-20261203-r1']))]
def one(row):
 ip,c=row;r=remote('next-scientific-archive-preflight-'+ip,ip,'CONFIG='+repr(c)+'\n'+s);(T/('tl-next-archive-preflight-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');return dict(ip=ip,**r)
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in configs]):
  try:
   v=f.result();print(json.dumps(dict(ip=v['ip'],units={j:dict(unit=s.get('unit'),terminal={k:(len(t)if k=='cases'and isinstance(t,list)else t)for k,t in s.get('terminal.json',{}).items()if k in('execution','validity','complete_observations','restored_members','cases','figure_sets')},failure=s.get('failure.json'),progress=s.get('progress.json'))for j,s in v['units'].items()})),flush=True)
  except Exception as e:print(json.dumps({'error':repr(e)}),flush=True)
