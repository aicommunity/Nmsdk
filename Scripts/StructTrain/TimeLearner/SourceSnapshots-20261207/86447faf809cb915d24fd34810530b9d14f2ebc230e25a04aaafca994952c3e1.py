from pathlib import Path
import subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');names=['CurrentStatus-20261130.ru.md','FleetLoadAndAssignments-20261130.ru.md','FrozenRecognitionResults-20261130.ru.md','MeasuredNsSearchLimits-20261130.ru.md','ModeMatrixReadiness-20261130.ru.md','VisualQA-NsGen-RejectedBasins-20261130.json','GoalProgress-20261130-SearchPolicies-PulseDependence-Load.json','SearchPolicyAndPulseDependence-20261130.ru.md','VisualQA-ClassicNsGen-cap32-20261130.json'];paths=['Docs/StructTrain/TimeLearner/'+n for n in names]
def git(*args):return subprocess.check_output(['git','-C',str(R),'-c','diff.ignoreSubmodules=all',*args],text=True,encoding='utf8',stderr=subprocess.STDOUT,timeout=120).strip()
assert git('branch','--show-current')=='codex/timelearner-science-followup-20261128'
assert not git('diff','--cached','--name-only')
git('diff','--check','--',*paths);git('add','--',*paths);staged=git('diff','--cached','--name-only').splitlines();assert set(staged)==set(paths);git('diff','--cached','--check');print(git('commit','-m','Record measured Ns limits, frozen pulse checks and fleet follow-up'));print('HEAD',git('rev-parse','HEAD'));print(git('push','origin','HEAD:refs/heads/codex/timelearner-science-followup-20261128'))
