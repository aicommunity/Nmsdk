from pathlib import Path
import os,json,datetime
base=Path('C:/Projects/TimeLearnerWorker');root=base/'jobs/windows-branch-count-two-sweeps-g2';result=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),root=str(root),exists=root.is_dir(),files=[],records={},native_inventory=None)
if root.is_dir():
 result['top_entries']=[dict(name=p.name,is_directory=p.is_dir(),bytes=p.stat().st_size if p.is_file()else None)for p in root.iterdir()]
 for relative in ['terminal.json','process-result.json','exception.json','train/process-result.json','train/process/limits-after.json','train/process/owner.json']:
  p=root/relative
  if p.is_file()and p.stat().st_size<64000:
   value=json.loads(p.read_bytes());result['records'][relative]={k:v for k,v in value.items()if k in('execution','all_processes_closed','runtime_provenance','reason','training_outcome','training_reason','native_process_completed','pid','start_time_100ns','birth_time','peak_job_memory_bytes','memory_bytes')}
 native=root/'train/native'
 if native.is_dir():
  files=0;total=0;links=[];largest=[]
  for directory,dirs,names in os.walk(native,followlinks=False):
   dirs[:]=[name for name in dirs if not(Path(directory)/name).is_symlink()and not(Path(directory)/name).is_junction()]
   for name in names:
    p=Path(directory)/name
    if p.is_symlink()or p.is_junction():links.append(str(p.relative_to(native)));continue
    if not p.is_file():continue
    size=p.stat().st_size;files+=1;total+=size;largest.append(dict(path=p.relative_to(native).as_posix(),bytes=size))
    assert files<=10000,'finite_native_inventory_limit'
  result['native_inventory']=dict(files=files,bytes=total,links=links,largest=sorted(largest,key=lambda r:r['bytes'],reverse=True)[:8])
print(json.dumps(result))
