from pathlib import Path
import subprocess,os,json,datetime
D=Path('E:/Science-Repo/TimeLearner-Documents');O=D/'_Maintenance/2026-12-06-storage-cleanup';P=Path('E:/Science-Repo/nmsdk-probe-budget-boundary').resolve(strict=True);B=P/'Bin';R=Path('E:/Science-Repo/nmsdk-capacitance-acceptance');C=Path('E:/Science-Repo/nmsdk-git/.git/modules/Bin')
assert P.parent==Path('E:/Science-Repo')and P.name=='nmsdk-probe-budget-boundary'and not P.is_symlink()and not P.is_junction()
env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}
def g(p,*args):return subprocess.check_output(['git','-C',str(p),*args],env=env,text=True,encoding='utf8').strip()
def gd(*args):return subprocess.check_output(['git','--git-dir',str(C),*args],env=env,text=True,encoding='utf8').strip()
head=g(P,'rev-parse','HEAD');assert head=='02434e5a205afba3a4a9a408daff4a18b3f97c6f';branch=g(P,'symbolic-ref','HEAD')
assert g(P,'status','--porcelain','--untracked-files=no')=='M Bin'
assert not g(P,'ls-files','--others','--exclude-standard')
ignored=g(P,'ls-files','--others','--ignored','--exclude-standard').splitlines();assert len(ignored)==31
assert all(n.startswith('Scripts/StructTrain/TimeLearner/')and'/__pycache__/'in n and n.endswith('.pyc')for n in ignored)
assert not g(B,'status','--porcelain','--untracked-files=all')and not g(B,'ls-files','--others','--ignored','--exclude-standard')
bh=g(B,'rev-parse','HEAD');bb=g(B,'symbolic-ref','HEAD');assert bh=='e0036af9665e0b5250a1ef0f0944a3adca61156f'
# The child is an independently registered clean linked worktree. Keep its Git common DB/ref.
gd('worktree','remove',str(B));assert not B.exists();assert gd('rev-parse',bb)==bh
assert g(P,'status','--porcelain','--untracked-files=no')=='D Bin'
g(R,'worktree','remove','--force',str(P));assert not P.exists();assert g(R,'rev-parse',branch)==head
result=dict(kind='retired_obsolete_TimeLearner_worktree',root=str(P),root_commit=head,root_branch=branch,Bin_commit=bh,Bin_branch=bb,all_branch_refs_preserved=True,generated_bytecode_removed=len(ignored),unique_results_removed=0,Axone_untouched=True,main_user_checkout_untouched=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'probe-budget-worktree-removal.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps(result))
