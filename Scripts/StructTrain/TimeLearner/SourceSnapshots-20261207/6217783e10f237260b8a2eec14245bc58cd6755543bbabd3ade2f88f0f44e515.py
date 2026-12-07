from pathlib import Path
import subprocess,os,json,datetime,time
T=Path(os.environ['TEMP']);rows=[];start=datetime.datetime.now(datetime.timezone.utc).isoformat();out=T/'tl-data4-allocated-sizes-20261206.json'
cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','du -x -B1 --max-depth=1 /media/user/Data']
err=T/'tl-data4-du-20261206.stderr.txt'
with err.open('wb')as e:
 p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=e,text=True,encoding='utf8',errors='replace')
 for line in p.stdout:
  parts=line.rstrip('\n').split('\t',1)
  if len(parts)!=2:continue
  n,path=parts;row=dict(path=path,allocated_bytes=int(n));rows.append(row)
  out.write_text(json.dumps(dict(kind='M40_Data4_allocated_directory_sizes',started_UTC=start,complete=False,rows=rows),ensure_ascii=False,indent=2),'utf8')
  print(json.dumps(dict(path=path,GiB=round(int(n)/1024**3,3))),flush=True)
 rc=p.wait()
result=dict(kind='M40_Data4_allocated_directory_sizes',started_UTC=start,finished_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),complete=rc==0,returncode=rc,rows=rows,stderr=err.read_text('utf8',errors='replace'))
out.write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps(dict(complete=result['complete'],returncode=rc,roots=len(rows),errors=result['stderr'][-1800:])),flush=True)
