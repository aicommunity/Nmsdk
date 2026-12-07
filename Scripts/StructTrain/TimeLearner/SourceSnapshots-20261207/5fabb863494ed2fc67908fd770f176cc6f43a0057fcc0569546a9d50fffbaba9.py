from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker')
actor=b/'source-two-sweep-recognition-worker-win-aq6'
sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel()
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tasks={},files={},kernel={},job_directories=[])
for name in ('TimeLearner-windows-delay-candidate-native-sdk-build-av3','TimeLearner-windows-branch-matched-duration-holdout-av9','TimeLearner-windows-delay-candidate-closed-build-audit-av21','TimeLearner-windows-delay-candidate-native132-av21','TimeLearnerQueue-delay-native132-av26','TimeLearner-windows-delay-candidate-closed-build-audit-av26','TimeLearner-windows-delay-candidate-native132-av26'):
    try:r['tasks'][name]=task(name)
    except Exception as e:r['tasks'][name]=dict(observation_error=str(e))
roots=[b/'jobs/windows-delay-candidate-native-sdk-build-av3']
roots.extend(p for p in (b/'jobs').glob('windows-branch-matched-duration-holdout-av9*') if p.is_dir())
roots.append(b/'controls/windows-branch-matched-duration-holdout-av9')
roots.extend([b/'controls/windows-delay-closed-audit-native132-queue-av21',b/'jobs/windows-delay-candidate-closed-build-audit-av21',b/'jobs/windows-delay-candidate-native132-av21',b/'controls/windows-delay-closed-audit-native132-queue-av26',b/'jobs/windows-delay-candidate-closed-build-audit-av26',b/'jobs/windows-delay-candidate-native132-av26'])
for root in roots:
    if not root.is_dir():continue
    r['job_directories'].append(root.relative_to(b).as_posix())
    for leaf in ('owner.json','state.json','supervisor-owner.json','queue-owner.json','orchestration.json','orchestration-terminal.json','orchestration-exception.json','terminal.json','exception.json','queue-terminal.json','queue-exception.json','build-result.json','result.json','build-process/owned-process.json','build-process/result.json','process/owned-process.json','process/result.json','native-process/owned-process.json','native-process/result.json','process-result.json','source-control.json','audit-verified.json','Branch-closure.json','gate-result.json','native-gate/process/owned-process.json','native-gate/process/result.json'):
        p=root/leaf
        if not p.is_file() or p.stat().st_size>128000:continue
        v=json.loads(p.read_bytes());name=p.relative_to(b).as_posix();r['files'][name]=v
        if leaf.endswith(('owner.json','owned-process.json')):
            try:r['kernel'][name]=live(api,k,v)
            except OSError as e:r['kernel'][name]=dict(observation_error=str(e),winerror=e.winerror)
    r.setdefault('root_file_names',{})[root.relative_to(b).as_posix()]=[p.name for p in root.iterdir() if p.is_file()]
    r.setdefault('actual_native_trials',{})[root.relative_to(b).as_posix()]=len(list((root/'native').glob('trial-*.json')))
    for leaf in ('build-process/stdout.log','build-process/stderr.log','build.stdout.log','build.stderr.log'):
        p=root/leaf
        if p.is_file():
            with p.open('rb') as f:
                f.seek(max(0,p.stat().st_size-3000));tail=f.read().decode('utf-8',errors='replace')
            r.setdefault('public_worker_log_tails',{})[p.relative_to(b).as_posix()]=tail
print(json.dumps(r,allow_nan=False))
