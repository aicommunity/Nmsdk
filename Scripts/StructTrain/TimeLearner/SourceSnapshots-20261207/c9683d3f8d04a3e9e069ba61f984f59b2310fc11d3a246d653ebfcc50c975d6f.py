from pathlib import Path
import subprocess,os,json
R=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-storage-maintenance/nmsdk-git');T=Path(os.environ['TEMP'])
p=subprocess.run(['rg','-l','nmsdk_structtrain_shared_working_data',str(R/'Docs'),'--glob','*.json'],capture_output=True,text=True,encoding='utf8');assert p.returncode in(0,1)
rows=[];files=0
for name in p.stdout.splitlines():
 f=Path(name)
 if f.stat().st_size>32*1024**2:continue
 try:x=json.loads(f.read_bytes())
 except(ValueError,UnicodeDecodeError):continue
 files+=1;todo=[x]
 while todo:
  x=todo.pop()
  if isinstance(x,dict):
   if x.get('kind')=='nmsdk_structtrain_external_object'and x.get('schema_version')==2:rows.append(dict(source=f.relative_to(R).as_posix(),reference=x))
   todo.extend(x.values())
  elif isinstance(x,list):todo.extend(x)
unique={r['reference']['sha256']for r in rows}
(T/'tl-data2-published-root-references-20261206.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
latest=[r for r in rows if any(t in r['source']for t in('20261205','Accepted','FinalScientific'))]
print(json.dumps(dict(metadata_files=files,references=len(rows),unique_objects=len(unique),examples=latest[:5]if latest else rows[:5]),ensure_ascii=False))
