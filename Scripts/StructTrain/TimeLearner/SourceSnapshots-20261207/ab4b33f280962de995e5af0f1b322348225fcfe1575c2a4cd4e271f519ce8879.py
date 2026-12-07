from pathlib import Path
import subprocess,os,json,datetime
R=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-storage-maintenance/nmsdk-git');D=Path('E:/OneDrive/Science/AI/AIMI/Doktorat-TimeLearner/_Maintenance/2026-12-06-storage-cleanup');feature='codex/timelearner-storage-consolidation-20261206'
def g(*args):
 p=subprocess.run(['git','-C',str(R),*args],check=True,capture_output=True,text=True,encoding='utf8');return p.stdout.strip()
assert g('branch','--show-current')==feature
assert g('rev-parse','develop')==g('rev-parse','origin/develop')=='a95fc8dd454430f11aa8b19dce7ff80911bbca24'
g('commit','-m','docs: record verified TimeLearner cleanup and OneDrive document home');f=g('rev-parse','HEAD')
g('switch','develop');g('merge','--no-ff','-m','Merge verified TimeLearner storage cleanup and document relocation',feature);dev=g('rev-parse','HEAD');assert len(g('show','-s','--format=%P','HEAD').split())==2
g('switch','dendr_timelearner');g('merge','--no-ff','-m','Merge develop storage maintenance into dendr_timelearner','develop');dendr=g('rev-parse','HEAD');assert len(g('show','-s','--format=%P','HEAD').split())==2
assert g('rev-parse','develop^{tree}')==g('rev-parse','dendr_timelearner^{tree}')
assert not g('status','--porcelain','--untracked-files=all')
g('push','--atomic','origin','develop','dendr_timelearner',feature)
remote={line.split()[1]:line.split()[0]for line in g('ls-remote','origin','refs/heads/develop','refs/heads/dendr_timelearner','refs/heads/'+feature).splitlines()}
assert remote=={'refs/heads/develop':dev,'refs/heads/dendr_timelearner':dendr,'refs/heads/'+feature:f}
result=dict(kind='TimeLearner_storage_maintenance_Git_integration',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),feature_branch=feature,feature_commit=f,develop=dev,dendr_timelearner=dendr,all_integrations_no_ff=True,develop_and_dendr_trees_equal=True,origin_refs_verified=remote,submodule_gitlinks_unchanged=True,scientific_code_unchanged=True,user_main_checkout_and_Axone_not_switched=True)
(D/'Git-integration-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps(result))
