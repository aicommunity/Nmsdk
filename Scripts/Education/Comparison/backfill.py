from history import *
for name in repos:
 d=lab/(name+'.git')
 missing=[r['blob'] for r in csv.DictReader((out/'Missing-Objects.csv').open(encoding='utf-8-sig')) if r['repository']==name]
 if not missing:continue
 url='https://github.com/aicommunity/'+name+'.git'
 print(name,len(missing),flush=True)
 for i in range(0,len(missing),150):
    git(d,'-c','pack.threads=2','fetch','--no-tags','--no-write-fetch-head','--no-auto-maintenance','--filter=blob:none',url,*missing[i:i+150],check=False)
