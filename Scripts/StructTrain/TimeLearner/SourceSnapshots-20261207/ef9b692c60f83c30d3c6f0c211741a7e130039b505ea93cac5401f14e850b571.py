from pathlib import Path
import datetime,json
base=Path('C:/Projects/TimeLearnerWorker');out=base/'jobs/windows-two-sweep-recognition-memory18-az13';r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={},log_inventory=[])
for p in out.rglob('*.log'):
 if not p.is_file():continue
 r['log_inventory'].append(dict(path=str(p.relative_to(out)),bytes=p.stat().st_size))
 if p.name in ('stdout.log','stderr.log'):
  with p.open('rb')as f:f.seek(max(0,p.stat().st_size-2600));r['files'][str(p.relative_to(out))]=f.read().decode(errors='replace')
print(json.dumps(r))
