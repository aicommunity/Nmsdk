from history import *
rows=list(csv.DictReader((out/'Repository-Coverage.csv').open(encoding='utf-8-sig')))
attempts=[]
for name in repos:
 d=lab/(name+'.git')
 url='https://github.com/aicommunity/'+name+'.git'
 pending=sorted(set(r['sha'] for r in rows if r['repository']==name and r['status']=='missing'))
 def get(batch):
    cmd=['git','-C',str(d),'--no-lazy-fetch','-c','pack.threads=2','-c','http.lowSpeedLimit=100','-c','http.lowSpeedTime=45',
         'fetch','--no-tags','--no-write-fetch-head','--no-auto-maintenance','--filter=blob:none',url,*batch]
    x=sp.run(cmd,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GCM_INTERACTIVE':'never'},capture_output=True)
    if x.returncode and len(batch)>1 and (name!='Nmsdk' or len(batch)>20):
        mid=len(batch)//2
        get(batch[:mid]);get(batch[mid:]);return
    for h in batch:attempts.append([name,h,x.returncode,x.stderr.decode(errors='replace')[-190:].strip()])
    write('Recovery','repository sha exit reply',attempts)
    print(name,len(attempts),x.returncode,flush=True)
 for i in range(0,len(pending),300):get(pending[i:i+300])
 have={r.split()[0] for r in git(d,'cat-file','--batch-check=%(objectname) %(objecttype)',stdin=''.join(h+'\n' for h in pending)).splitlines() if not r.endswith(' missing')}
 git(d,'update-ref','--stdin',stdin=''.join('update refs/audit/objects/'+h+' '+h+'\n' for h in sorted(have)))
 for r in rows:
    if r['repository']==name and r['sha'] in have:r['status']='available'
 write('Repository-Coverage','repository source ref sha status',[r.values() for r in rows])
