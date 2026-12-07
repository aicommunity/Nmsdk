import subprocess,json
s='''from pathlib import Path
import subprocess,json,shutil
p=subprocess.run(['ps','-C','du','-o','pid=,etimes=,stat=,pcpu=,rss='],capture_output=True,text=True)
rows=[]
for line in p.stdout.splitlines():
 q=line.split();pid=q[0];r=dict(pid=int(pid),elapsed_seconds=int(q[1]),state=q[2],CPU_percent=float(q[3]),RSS_KiB=int(q[4]))
 try:r['wchan']=(Path('/proc')/pid/'wchan').read_text().strip();r['io']=(Path('/proc')/pid/'io').read_text()
 except OSError:pass
 rows.append(r)
z=shutil.disk_usage('/media/user/Data')
print(json.dumps(dict(processes=rows,Data4=dict(total_bytes=z.total,used_bytes=z.used,free_bytes=z.free))))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=40)
print(p.returncode,p.stdout[-2500:],p.stderr[-900:])
