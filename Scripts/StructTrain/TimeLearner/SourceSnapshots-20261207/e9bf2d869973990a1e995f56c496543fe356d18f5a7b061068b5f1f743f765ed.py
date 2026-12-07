from pathlib import Path
import os,json,shutil,hashlib
base=Path('C:/Projects/TimeLearnerWorker')
names=('windows-elder-single-sweep-baseline8-a1','windows-elder-baseline8-audit-recovery-a1','windows-elder-fixed-threshold8-a1')
out={'jobs':{},'disk':shutil.disk_usage(base)._asdict()}
for name in names:
    folder=base/'jobs'/name
    rows=[]
    for directory,children,files in os.walk(folder,followlinks=False):
        for leaf in children+files:
            p=Path(directory)/leaf
            assert not p.is_symlink() and not p.is_junction(), str(p)
        for leaf in files:
            p=Path(directory)/leaf
            rows.append({'path':p.relative_to(folder).as_posix(),'bytes':p.stat().st_size})
    out['jobs'][name]={'files':len(rows),'bytes':sum(p['bytes'] for p in rows),'largest':sorted(rows,key=lambda r:r['bytes'],reverse=True)[:12]}
    for leaf in ('terminal.json','source-before-after.json'):
        p=folder/leaf
        if p.is_file():out['jobs'][name][leaf]=json.loads(p.read_bytes())
archive=Path('//10.245.1.12/Nmsdk-StructTrainExpArchive')
try:out['archive_marker_readable']=(archive/'archive.root.json').is_file()
except OSError as error:out['archive_marker_error']=type(error).__name__+': '+str(error)
print(json.dumps(out))
