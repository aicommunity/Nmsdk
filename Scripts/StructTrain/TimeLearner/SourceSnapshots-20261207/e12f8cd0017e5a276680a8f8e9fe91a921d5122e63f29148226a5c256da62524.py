from pathlib import Path
import subprocess,os,json,datetime,ast
T=Path(os.environ['TEMP']);m=json.loads((T/'tl-data4-allocated-sizes-20261206.json').read_bytes());epoch=datetime.datetime.fromisoformat(m['started_UTC']).timestamp()
s=r'''
from pathlib import Path
import os,json,signal,shutil
pid=3943477;p=Path('/proc')/str(pid);stopped=False
if p.exists():
 cmd=(p/'cmdline').read_bytes().split(b'\0');assert cmd[:-1]==[b'du',b'-x',b'-B1',b'--max-depth=1',b'/media/user/Data'],cmd
 stat=(p/'stat').read_text().rsplit(') ',1)[1].split();boot=int(next(l.split()[1]for l in Path('/proc/stat').read_text().splitlines()if l.startswith('btime ')));started=boot+int(stat[19])/os.sysconf('SC_CLK_TCK')
 assert abs(started-LAUNCH)<20,(started,LAUNCH)
 assert(p/'status').stat().st_uid==os.getuid()
 os.kill(pid,signal.SIGTERM);stopped=True
z=shutil.disk_usage('/media/user/Data');print(json.dumps(dict(stopped_only_own_recursive_reader=stopped,reason='Top-level research footprint estimated from filesystem occupancy; expensive legacy-directory breakdown is incomplete',total_bytes=z.total,used_bytes=z.used,free_bytes=z.free,data_files_changed=False)))
'''.replace('LAUNCH',repr(epoch));ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=40)
assert p.returncode==0,p.stderr[-1500:];x=json.loads(p.stdout);(T/'tl-data4-final-filesystem-accounting-20261206.json').write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(x))
