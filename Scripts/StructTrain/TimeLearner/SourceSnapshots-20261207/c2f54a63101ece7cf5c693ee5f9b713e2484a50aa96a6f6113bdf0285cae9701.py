from tl_data4_ops_20261206 import *
s="""from pathlib import Path
import json
O=Path('/media/user/Data/TimeLearnerRefactor/maintenance/Data4Consolidation-20261206-a1/frozen-Git-pack-inode-assessment-a1');print((O/'result.json').read_text())
"""
x=remote(17,s);groups=[]
for g in x['groups']:
 paths=[__import__('pathlib').PurePosixPath(f['path']).relative_to('/media/user/Data/TLAgent-offload').as_posix()for f in g['files']if f['nlink']==1]
 for start in range(0,len(paths),64):
  part=paths[start:start+64]
  if len(part)>1:groups.append(part)
assert len(groups)==4
cfg=dict(groups=groups,discovery=dict(kind='fresh_inode_assessment',preexisting_shared_files_excluded=True,source_files=sum(len(g)for g in groups)),base=BASE[17],output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/frozen-Git-independent-pack-copies-a2')
s=(T/'tl_launch_large_Data4_dedup_20261206.py').read_text(encoding='utf8');start=s.index("w=r'''")+len("w=r'''");end=s.index("'''\ncode=",start);w=s[start:end]
w=w.replace("operators/data4-storage-993df2e6dc0e-20261206","operators/data4-storage-ae918ee33d04-20261206").replace("R=Path('/media/user/Data/TLAgent-offload/dynamics-logs-20261022')","R=Path('/media/user/Data/TLAgent-offload')").replace('M40-frozen-historical-dynamics-groups-20261206-a1','M40-frozen-independent-Git-pack-copies-20261206-a2').replace('_maintenance-dedup-20261206-a1','_maintenance-independent-Git-pack-dedup-20261206-a2').replace('explicit_historical_offload_closed_scope','closed_October_archived_Git_pack_byte_copies')
w=w.replace('import Reservations\n','import Reservations,ReservationError\n');a=w.index('lease=reg.reserve(');b=w.index('\nstop=threading.Event()',a);line=w[a:b];w=w[:a]+"deadline=time.monotonic()+7200\nwhile True:\n try:\n  "+line+";break\n except ReservationError as e:\n  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise\n  time.sleep(10)\n"+w[b:]
# Recheck that no other process holds these exact pack inodes before sharing.
a=" os.nice(10);J=R/"
b=""" os.nice(10)
 identities={}
 for names in cfg['groups']:
  for name in names:
   p=R/name;s=p.lstat();assert s.st_nlink==1;identities[(s.st_dev,s.st_ino)]=str(p)
 opened=[]
 for proc in Path('/proc').glob('[0-9]*'):
  try:
   if proc.stat().st_uid!=os.getuid():continue
   for fd in(proc/'fd').iterdir():
    try:
     s=fd.stat()
     if(s.st_dev,s.st_ino)in identities:opened.append(dict(pid=proc.name,path=identities[(s.st_dev,s.st_ino)]))
    except(FileNotFoundError,PermissionError,ProcessLookupError):pass
  except(FileNotFoundError,PermissionError,ProcessLookupError):pass
 assert not opened,opened
 J=R/"""
assert a in w;w=w.replace(a,b);code='CONFIG='+repr(cfg)+'\n'+w;compile(code,'frozen-independent-Git-pack-dedup','exec')
y=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',cfg['output'],code,'Data4-frozen-independent-Git-pack-byte-dedup',memory=1024**3,wall=18000);save('tl-data4-frozen-independent-Git-pack-dedup-a2-launch-20261206.json',y);print(json.dumps(y))
