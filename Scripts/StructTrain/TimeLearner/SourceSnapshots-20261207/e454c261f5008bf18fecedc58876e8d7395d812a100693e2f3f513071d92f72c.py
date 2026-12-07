from pathlib import Path
import os,subprocess,json,concurrent.futures,collections,time,re
T=Path(os.environ['TEMP']).resolve();O=T/'tl-global-Git-reachability-20261206';O.mkdir(exist_ok=True)
repos=['Nmsdk','Nmsdk-Bin','Nmsdk-PulseLib','Rdk','Nmsdk-MotionControlLib','Rdk-BasicLib','Rdk-CvBasicLib','Rdk-HardwareLib']
env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GCM_INTERACTIVE':'Never','GIT_NO_LAZY_FETCH':'1'}
def one(name):
 p=O/(name+'.git');url='https://github.com/aicommunity/'+name+'.git'
 if not p.exists():subprocess.run(['git','init','--bare','--quiet',str(p)],check=True,env=env)
 def g(*a):return subprocess.check_output(['git','--git-dir='+str(p),*a],env=env,stderr=subprocess.PIPE,timeout=500)
 if not (p/'reachability.json').exists():
  g('config','remote.origin.url',url);g('config','remote.origin.promisor','true');g('config','remote.origin.partialclonefilter','tree:0')
  g('fetch','--no-tags','--no-recurse-submodules','--filter=tree:0','origin','+refs/heads/*:refs/remotes/origin/*')
  heads=dict(l.split('\t')for l in g('for-each-ref','--format=%(refname)\t%(objectname)','refs/remotes/origin').decode().splitlines())
  commits=set(g('rev-list','--all').decode().splitlines())
  (p/'reachability.json').write_text(json.dumps(dict(repository=name,origin=url,heads=heads,reachable_commits=sorted(commits),observed_unix=time.time())),encoding='utf8')
 x=json.loads((p/'reachability.json').read_bytes());print(name,len(x['heads']),len(x['reachable_commits']),flush=True)
 return x
with concurrent.futures.ThreadPoolExecutor(4)as pool:results=list(pool.map(one,repos))
all_known=set(c for x in results for c in x['reachable_commits']);rows=[]
for h in ['11','17','12','4','8','14']:
 x=json.loads(json.loads((T/f'tl-consolidation-Git-{h}-20261206.json').read_bytes())['stdout'])
 for r in x['repositories']:
  for b in r['branches']:
   rows.append(dict(host=h,repository=r['repository'],common_dir=r['common_dir'],origin=r['origin'],branch=b['name'],commit=b['commit'],protected_Axone=b['protected_Axone'],published_ancestor=b['commit']in all_known))
summary=collections.Counter('protected'if r['protected_Axone']else'published'if r['published_ancestor']else'private_or_old_history'for r in rows)
unique={r['commit']for r in rows if not r['published_ancestor']and not r['protected_Axone']}
out=dict(kind='TimeLearner_global_remote_commit_reachability',rows=rows,summary=dict(summary),unknown_unique_commits=len(unique),published_heads={x['repository']:x['heads']for x in results},old_history_mapping_not_yet_applied=True,branches_pushed=False)
(O/'fleet-branch-classification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print('SUMMARY',dict(summary),'unknown_unique',len(unique),flush=True)
for origin,count in collections.Counter(r['origin']or'NO_ORIGIN'for r in rows if not r['published_ancestor']).most_common(10):print(origin,count)
