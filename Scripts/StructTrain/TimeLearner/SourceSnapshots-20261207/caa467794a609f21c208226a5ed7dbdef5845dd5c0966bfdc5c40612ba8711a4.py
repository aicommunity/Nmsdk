from pathlib import Path
import hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-branch-count-m4-a3';spec=json.loads((c/'specification.json').read_bytes())
def record(p):return dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
original=Path(spec['original_job']['path']);job=Path(spec['job_file']['path'])
assert record(original)==spec['original_job'] and record(job)==spec['job_file']
j=json.loads(job.read_bytes());cfg=j['configuration'];out=dict(original=record(original),baseline_job=record(job),
    baseline_specification=record(c/'specification.json'),baseline_job_sha256=j['sha256'],
    run_id=cfg['run_id'],configuration_keys=list(cfg),model_keys=list(cfg['model']),
    model_inputs=cfg['model']['inputs'],normalization=cfg['model']['normalization'],branch=cfg['model']['branch'],
    search=cfg['search'],maximum_model_seconds=cfg['maximum_model_seconds'],maximum_wall_seconds=cfg['maximum_wall_seconds'])
native=b/'jobs/windows-branch-count-m4-a3/native'
out['baseline_native_files']=[dict(name=p.name,bytes=p.stat().st_size) for p in native.iterdir() if p.is_file() and p.name in ('execution.json','initial-state.json','job.json')]
print(json.dumps(out))
