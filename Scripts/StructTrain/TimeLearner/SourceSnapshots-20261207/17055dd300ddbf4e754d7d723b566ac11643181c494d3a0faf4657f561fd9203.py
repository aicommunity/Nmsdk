from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');v={}
for name in ('windows-terminal-physical-data8-sdk-build-a1','windows-terminal-physical-data8-closed-build-audit-a1','windows-terminal-physical-data8-native78-a1'):
 p=b/'jobs'/name;v[name]=dict(entries=[x.name for x in p.iterdir()],owned_processes=[str(x.relative_to(p)) for x in p.rglob('owned-process.json')])
print(json.dumps(v))
