from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json
root=407914;todo=[root];rows=[]
while todo and len(rows)<20:
 pid=todo.pop(0);p=Path('/proc')/str(pid)
 if not p.exists():continue
 children=(p/'task'/str(pid)/'children').read_text().split();todo.extend(map(int,children));stat=(p/'stat').read_text().rsplit(') ',1)[1].split()
 rows.append(dict(pid=pid,state=stat[0],start_ticks=stat[19],wchan=(p/'wchan').read_text(),cmdline=(p/'cmdline').read_bytes().replace(b'\\0',b' ').decode(errors='replace')[:600],children=children))
print(json.dumps(rows))
'''
r=remote('physical-snapshot-build-actual-descendants','12',s,timeout=45);(T/'tl-physical-snapshot-build-actual-descendants-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
