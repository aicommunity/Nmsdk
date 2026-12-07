import datetime,json,os,subprocess,sys
from pathlib import Path
T=Path(os.environ['TEMP']);I=Path('E:/Science-Repo/nmsdk-accepted-integration-20261205')
f=json.loads((T/sys.argv[1]).read_bytes());feature=f['feature'];old=f['parent'];out=T/sys.argv[2];title=sys.argv[3]
def git(*a):return subprocess.check_output(['git','-C',str(I),*a],text=True).strip()
assert git('branch','--show-current')=='develop'and git('rev-parse','HEAD')==old and not git('status','--porcelain')
assert git('rev-parse','dendr_timelearner')==old and 'branch refs/heads/dendr_timelearner'not in git('worktree','list','--porcelain').splitlines()
assert {l.split()[0]for l in git('ls-remote','origin','refs/heads/develop','refs/heads/dendr_timelearner').splitlines()}=={old}
subprocess.run(['git','-C',str(I),'-c','merge.autoStash=false','merge','--no-ff',feature,'-m',title],check=True)
merge=git('rev-parse','HEAD');parents=git('rev-list','--parents','-n','1',merge).split()[1:]
assert parents==[old,feature]and git('rev-parse',merge+'^{tree}')==git('rev-parse',feature+'^{tree}')
links={}
for line in git('ls-tree',merge,'Bin','Libraries/Nmsdk-PulseLib','Rdk').splitlines():
    meta,path=line.split('\t');links[path]=meta.split()[2]
assert links=={'Bin':'74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93','Libraries/Nmsdk-PulseLib':'48bfa11879afeca5c9381e77efbeb2d5236b606b','Rdk':'33e9b664306b49ad93d2fd7886c249f1026407fa'}
subprocess.run(['git','-C',str(I),'update-ref','refs/heads/dendr_timelearner',merge,old],check=True)
proof=dict(kind='accepted_timelearner_root_documentation_noff_merge',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),previous=dict(develop=old,dendr_timelearner=old),feature=feature,merge=merge,parents=parents,tree_identical_to_reviewed_feature=True,children_unchanged=False,Pulse_changed_Docs_only=True,Pulse_Core_unchanged=True,gitlinks=links,new_Native_calls=0,whole_plan_complete=False,publication='pending')
out.write_text(json.dumps(proof,indent=2),encoding='utf8')
subprocess.run(['git','-C',str(I),'push','--atomic','origin','refs/heads/develop:refs/heads/develop','refs/heads/dendr_timelearner:refs/heads/dendr_timelearner'],check=True)
witness=dict(line.split()[::-1]for line in git('ls-remote','origin','refs/heads/develop','refs/heads/dendr_timelearner').splitlines());assert set(witness.values())=={merge}
proof.update(publication='verified',origin_branches=witness);out.write_text(json.dumps(proof,indent=2),encoding='utf8');print(json.dumps(proof))
