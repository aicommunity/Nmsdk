from pathlib import Path
import collections,json
P=Path('E:/Science-Repo/TimeLearner-Documents/_Maintenance/2026-12-06-storage-cleanup/document-support-retirement-plan.json');x=json.loads(P.read_bytes());c=collections.Counter(r['ino']for r in x['rows']);print(json.dumps(dict(files=x['files'],logical_GiB=round(x['logical_bytes']/1024**3,3),duplicate_inodes=sum(v-1 for v in c.values()if v>1))))
