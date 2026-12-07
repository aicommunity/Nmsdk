from pathlib import Path
import json,sys,hashlib,importlib.util
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-candidate-cap-tools-win-dp6'));sys.dont_write_bytecode=True;c=b/'controls/classic-n0-length4-cap8-dp17';parent=b/'controls/Classic-candidate-cap-pair-dp17';r={'files':{},'parent_files':[p.name for p in parent.iterdir()if p.is_file()]}
for p in(c/'audit-process-result.json',c/'audit-stdout.log',c/'audit-stderr.log',c/'audit-result.json'):
 if p.exists():r['files'][str(p)]=p.read_text(errors='replace')[-7000:]
print(json.dumps(r))
