from pathlib import Path
import json
root=Path('C:/Projects/TimeLearnerWorker/jobs/windows-recognition-image-portability11-a1')
result={}
for name in ('tests.json','process-result.json','terminal.json'):
    p=root/name
    if p.is_file():result[name]=json.loads(p.read_bytes())
for name in ('process/stdout.log','process/stderr.log'):
    p=root/name
    if p.is_file():
        with p.open('rb') as f:f.seek(max(0,p.stat().st_size-13000));result[name]=f.read(13000).decode('utf-8',errors='replace')
print(json.dumps(result))
