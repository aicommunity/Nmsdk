from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-measured-count-calibration-primary-collection-v1';d=json.loads((c/'specification.json').read_bytes());out={};total=0
for name,root in d['roots'].items():
 root=Path(root);files=[p for p in root.rglob('*')if p.is_file()and'.git'not in p.relative_to(root).parts and p.suffix.lower()!='.ps1'];size=sum(p.stat().st_size for p in files);total+=size;out[name]=dict(files=len(files),bytes=size,largest=[dict(path=str(p.relative_to(root)),bytes=p.stat().st_size)for p in sorted(files,key=lambda p:p.stat().st_size)[-5:]])
print(json.dumps(dict(roots=out,total_bytes=total)))
