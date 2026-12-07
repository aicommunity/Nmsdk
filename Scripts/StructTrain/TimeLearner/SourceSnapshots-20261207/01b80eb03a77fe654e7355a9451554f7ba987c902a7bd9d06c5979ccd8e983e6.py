from tl_data4_ops_20261206 import *
import concurrent.futures
commands=[]
commands.append([sys.executable,'-B',str(T/'tl_build_published_host_catalogue_20261206.py'),'14','--label','closed-result-pack-a1','--history','main=tl-data4-Windows14-main-published-batches-20261206.json','--history','extra=tl-data4-Windows14-extra-published-batches-20261206.json'])
commands.append([sys.executable,'-B',str(T/'tl_build_published_host_catalogue_20261206.py'),'4','--label','closed-result-pack-a1','--history','prefix=tl-data4-completed-host-4-prefix-a1-published-batches-20261206.json','--history','remaining=tl-data4-completed-host-4-remaining-a2-published-batches-20261206.json'])
c=[sys.executable,'-B',str(T/'tl_build_published_host_catalogue_20261206.py'),'11','--label','closed-result-pack-a1']
for i in range(1,10):c+=['--history','a'+str(i)+'=tl-data4-completed-host-11-elder-a'+str(i)+'-published-batches-20261206.json']
c+=['--history','link-repair=tl-data4-completed-host-11-link-repair-a1-published-batches-20261206.json'];commands.append(c)
def one(c):
 p=subprocess.run(c,capture_output=True,timeout=300);print(json.dumps(dict(host=c[3],returncode=p.returncode,stdout=p.stdout.decode(errors='replace')[-1000:],stderr=p.stderr.decode(errors='replace')[-1000:])),flush=True)
with concurrent.futures.ThreadPoolExecutor(3)as pool:list(pool.map(one,commands))
