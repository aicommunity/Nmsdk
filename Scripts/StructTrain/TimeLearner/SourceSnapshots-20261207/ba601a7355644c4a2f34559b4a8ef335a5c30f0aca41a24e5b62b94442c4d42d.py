from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');r={}
for name in ['classic-policy4-recognition-baseline-dj10','classic-policy4-actual-threshold-dk10']:
 c=b/'controls'/name;r[name]={n:(json.loads((c/n).read_bytes())if n.endswith('.json')else(c/n).read_text())for n in ['request.json','worker.py']}
print(json.dumps(r))
