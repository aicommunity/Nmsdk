from pathlib import Path
import collections,json
D=Path('E:/Science-Repo/TimeLearner-Documents');p=D/'_Maintenance/2026-12-06-storage-cleanup/document-support-retirement-plan.json';x=json.loads(p.read_bytes());c=collections.Counter(r['ino']for r in x['rows']);r=[r for r in x['rows']if c[r['ino']]>1];print(json.dumps(dict(files=len(r),MiB=round(sum(z['bytes']for z in r)/1024**2,2),samples=[z['path']for z in r[:4]])))
