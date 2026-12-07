from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker/jobs');out={}
for name,path in [('source_resistance_N1',b/'windows-offline-n4-branch-on-a2/science-preflight/native/initial-state.json'),('count_N0',b/'windows-branch-count-m4-a2/preflight/native/initial-state.json')]:
 if path.exists():
  v=json.loads(path.read_bytes());out[name]=dict(path=str(path),model_revision=v['identity']['sha256'],parameters=v['parameters'],nodes=len(v['identity']['model']['nodes']))
print(json.dumps(out))
