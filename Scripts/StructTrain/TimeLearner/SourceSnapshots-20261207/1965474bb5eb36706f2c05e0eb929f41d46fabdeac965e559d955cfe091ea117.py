from pathlib import Path
import os,subprocess,json
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');I=Path('E:/Science-Repo/nmsdk-accepted-integration-20261205');T=Path(os.environ['TEMP']);env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GCM_INTERACTIVE':'never'}
def git(P,*a,timeout=60):
 p=subprocess.run(['git','-c','submodule.recurse=false','-C',str(P),*a],capture_output=True,text=True,env=env,timeout=timeout)
 if p.returncode:raise ValueError(str(a)+':'+p.stdout[-800:]+p.stderr[-1400:])
 return p.stdout.strip()
branch='codex/timelearner-final-scientific-reports-20261205';old='ca40335068c16f7a8c0b3c161418cf6070b32b7f';feature='16b1475465ba5592ea438fe98d795f0167d9ffe0'
assert git(R,'branch','--show-current')==branch and git(R,'rev-parse','HEAD')==feature and not git(R,'status','--porcelain','--ignore-submodules=all')
assert git(I,'branch','--show-current')=='develop'and git(I,'rev-parse','HEAD')==old and not git(I,'status','--porcelain','--ignore-submodules=all')
git(I,'fetch','--no-tags','--no-recurse-submodules','origin','refs/heads/develop:refs/remotes/origin/develop','refs/heads/dendr_timelearner:refs/remotes/origin/dendr_timelearner')
assert all(git(I,'rev-parse',n)==old for n in ('origin/develop','origin/dendr_timelearner','dendr_timelearner'))
git(I,'-c','user.name=TimeLearner','-c','user.email=timelearner@local','merge','--no-ff','--no-edit',branch)
head=git(I,'rev-parse','HEAD');parents=git(I,'rev-list','--parents','-n','1','HEAD').split()[1:];assert parents==[old,feature]and git(I,'rev-parse','HEAD^{tree}')==git(R,'rev-parse','HEAD^{tree}')
children={'Bin':'74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93','Libraries/Nmsdk-PulseLib':'025652b1fbe94094edd2a44328c46ed02aeac9b9','Rdk':'33e9b664306b49ad93d2fd7886c249f1026407fa'}
assert all(git(I,'rev-parse','HEAD:'+p)==v for p,v in children.items());git(I,'update-ref','refs/heads/dendr_timelearner',head,old)
proof=dict(kind='timelearner_finite_scientific_block_noff_integration',root=head,parents=parents,accepted_feature=feature,prior_root=old,children=children,children_changed=False,finite_new10_scientific_block_accepted=True,whole_plan_complete=False,issued_DOCX_unchanged=True,new_DOCX_released=False,user_main_directory_changed=False)
path=T/'tl-final-scientific-block-root-published-noff-20261205.json';path.write_text(json.dumps(proof,indent=2),'utf8')
try:proof['push']=git(I,'push','--atomic','origin','develop:develop','dendr_timelearner:dendr_timelearner',branch+':'+branch)
except subprocess.TimeoutExpired:proof['push_transport_timeout']=True
path.write_text(json.dumps(proof,indent=2),'utf8')
refs=git(I,'ls-remote','--heads','origin','develop','dendr_timelearner',branch);rows=dict((n,h)for h,n in(x.split()for x in refs.splitlines()));assert rows['refs/heads/develop']==rows['refs/heads/dendr_timelearner']==head and rows['refs/heads/'+branch]==feature
proof.update(published=True,remote_refs=rows);path.write_text(json.dumps(proof,indent=2),'utf8');print(json.dumps(proof))
