from tl_data4_ops_20261206 import *
import collections
G=T/'tl-global-Git-reachability-20261206'
graphs={}
for p in G.glob('*.git/reachability.json'):
 x=json.loads(p.read_bytes());graphs[x['repository']]=set(x['reachable_commits'])
graphs['Nmsdk-PulseLib'].update(['364e05f0149a54a75325d7ec8ae02c5fbb120ff8','eee2a5e07864986bed1fd407f4a6fe5c5ac31190'])
graphs['Nmsdk'].add('5709037e38a20f46a6ea218f833930eac758f3c4')
public_any=set().union(*graphs.values())
allrows=[];errors={};summaries=[]
for h in(11,17,12,4,8,14):
 repos={};es=[]
 for prefix in('tl-consolidation-Git-','tl-consolidation-extra-Git-'):
  x=json.loads(json.loads((T/(prefix+str(h)+'-20261206.json')).read_bytes())['stdout'])
  for r in x['repositories']:repos[r['common_dir']]=r
  es+=x['errors']
 errors[h]=es
 for r in repos.values():
  origin=r.get('origin')or'';name=origin.replace(':','/').removesuffix('.git').rstrip('/').split('/')[-1]
  for branch in r['branches']:
   sha=branch['commit'];protected=branch.get('protected_Axone',False)or any(z in(r['repository']+' '+branch['name']).lower()for z in('axone','arbor'))
   category=('protected_other_research'if protected else'published_ancestor'if sha in public_any else'private_data_or_control'if not origin else'offline_source_projection'if'nonexistent-offline'in origin else'unresolved_remote_reachability')
   allrows.append(dict(host=h,repository=r['repository'],common_dir=r['common_dir'],origin=origin,branch=branch['name'],commit=sha,category=category))
 summaries.append(dict(host=h,common_repositories=len(repos),branches=sum(len(r['branches'])for r in repos.values()),initial_read_errors=len(es)))
save('tl-fleet-all-modules-branch-audit-20261206.json',dict(rows=allrows,hosts=summaries,counts=dict(collections.Counter(r['category']for r in allrows)),unresolved=[r for r in allrows if r['category']=='unresolved_remote_reachability']))
print(json.dumps(dict(hosts=summaries,counts=dict(collections.Counter(r['category']for r in allrows)),unresolved_examples=[r for r in allrows if r['category']=='unresolved_remote_reachability'][:5]),ensure_ascii=False),flush=True)
def examine(h):
 s=r'''
from pathlib import Path
import os,subprocess,json,shutil
errors=ERRORS;out=[];git=shutil.which('git')or'C:/Program Files/Git/cmd/git.exe'
for row in errors:
 p=Path(row['path']);item={'path':str(p)}
 for name,args in [('refs',['for-each-ref','--format=%(refname) %(objectname)']),('git_dir',['rev-parse','--git-dir']),('head_symbol',['symbolic-ref','-q','HEAD'])]:
  q=subprocess.run([git,'-c','safe.directory='+str(p),'-C',str(p),*args],capture_output=True,timeout=20,creationflags=0x08000000 if os.name=='nt'else 0,env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1'})
  item[name]={'returncode':q.returncode,'stdout':q.stdout.decode(errors='replace')[-1200:],'stderr':q.stderr.decode(errors='replace')[-1200:]}
 item['category']='valid_repository_no_refs'if item['refs']['returncode']==0 and not item['refs']['stdout'].strip()else'not_valid_git_repository'if item['git_dir']['returncode']else'refs_or_git_error_requires_review'
 out.append(item)
print(json.dumps(out))
'''.replace('ERRORS',repr(errors[h]))
 x=remote(h,s,timeout=300);save('tl-fleet-Git-initial-error-classification-'+str(h)+'-20261206.json',x)
 return dict(host=h,counts=dict(collections.Counter(r['category']for r in x)),remaining=[r for r in x if r['category']=='refs_or_git_error_requires_review'])
with concurrent.futures.ThreadPoolExecutor(4)as ex:result=list(ex.map(examine,[h for h in errors if errors[h]]))
save('tl-fleet-Git-initial-errors-final-summary-20261206.json',result)
for row in result:print(json.dumps(dict(host=row['host'],counts=row['counts'],remaining=len(row['remaining']),examples=row['remaining'][:3]),ensure_ascii=False),flush=True)
