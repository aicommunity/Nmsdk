from pathlib import Path
import json,os
b=Path('C:/Projects/TimeLearnerWorker');roots=['controls/windows-delay-closed-audit-native132-queue-av26','controls/windows-delay-fixture-closed-audit-native18-queue-ax40','jobs/windows-delay-candidate-native132-av26','jobs/windows-delay-candidate-closed-build-audit-av26','jobs/windows-delay-fixture-native18-ax40','jobs/windows-delay-fixture-closed-build-audit-ax40','jobs/windows-delay-connected-fixture-native-sdk-build-ax3'];rows=[];files=[]
for name in roots:
 total=0;count=0
 for folder,children,names in os.walk(b/name):
  children[:]=[n for n in children if n!='.git']
  for leaf in names:
   p=Path(folder)/leaf;size=p.stat().st_size;total+=size;count+=1;files.append(dict(path=str(p.relative_to(b)),bytes=size))
 rows.append(dict(path=name,files=count,bytes=total))
print(json.dumps(dict(groups=rows,total_bytes=sum(r['bytes']for r in rows),largest=sorted(files,key=lambda v:v['bytes'],reverse=True)[:12])))
