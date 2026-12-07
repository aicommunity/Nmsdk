from pathlib import Path
import json

root = Path('C:/Projects/TimeLearnerWorker/jobs/windows-elder-single-sweep-baseline8-a1')
result = {}
for name in ('audit-process/stdout.log', 'audit-process/stderr.log'):
    path = root / name
    if path.is_file():
        with path.open('rb') as stream:
            stream.seek(max(0, path.stat().st_size - 14000))
            result[name] = {'bytes': path.stat().st_size, 'tail': stream.read(14000).decode('utf-8', errors='replace')}
for name in ('native-audit.json', 'metrics.json', 'observations-readback.json', 'native/summary.json', 'native/run-manifest.json'):
    path = root / name
    if path.is_file():
        item = {'bytes': path.stat().st_size}
        if path.stat().st_size < 100000:
            item['content'] = json.loads(path.read_bytes())
        result[name] = item
result['native_files'] = [{'name': p.name, 'bytes': p.stat().st_size} for p in sorted((root / 'native').iterdir()) if p.is_file()]
print(json.dumps(result))
