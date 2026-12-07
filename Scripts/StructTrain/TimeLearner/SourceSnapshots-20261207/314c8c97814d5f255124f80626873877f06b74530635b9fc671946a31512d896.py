import subprocess,json
s='''from pathlib import Path
import json,sqlite3
B=Path('/media/user/Data/TimeLearnerRefactor');out=[]
for p in B.glob('resource-reservations*.sqlite3'):
 c=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
 schema=[r[0]for r in c.execute("select name from sqlite_master where type='table'")];held=[dict(r)for r in c.execute("select job_id,resources from leases where state='held'")];pol=[]
 if'policy'in schema:pol=[dict(r)for r in c.execute('select * from policy')]
 out.append(dict(path=str(p),tables=schema,held=held,policy=pol));c.close()
print(json.dumps(out))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=40)
print(p.returncode,p.stdout[-6500:],p.stderr[-1000:])
