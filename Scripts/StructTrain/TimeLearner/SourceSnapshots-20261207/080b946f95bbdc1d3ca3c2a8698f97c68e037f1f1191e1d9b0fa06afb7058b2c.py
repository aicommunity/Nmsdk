from pathlib import Path
import os,subprocess,json,concurrent.futures
T=Path(os.environ['TEMP'])
configs=[('11','/home/user/timelearner-refactor','python3'),('12','/home/user/Nmsdk-experiments','python3'),('4','/home/user/Nmsdk-experiments','python3'),('17','/media/user/Data/TimeLearnerRefactor','python3'),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe'),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]
def one(c):
 h,b,py=c
 s="from pathlib import Path\nimport json,shutil\nO=Path("+repr(b+"/maintenance/Data4Consolidation-20261206-a1/outside-"+h)+")\nx={'host':"+repr(h)+",'free_bytes':shutil.disk_usage(O).free}\nfor n in ['payload/progress.json','payload/result.json','payload/failure.json','controller.log']:\n p=O/n\n x[n]=(p.read_text(encoding='utf8',errors='replace')[-2500:] if n.endswith('.log') else json.loads(p.read_bytes()))if p.is_file()else None\nprint(json.dumps(x))\n"
 a=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8']
 if h!='12':a+=['-J','user@10.245.1.12']
 a+=['user@10.245.1.'+h,'"'+py+'" -X utf8 -B -'if h in ('8','14')else'python3 -B -']
 p=subprocess.run(a,input=s,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=40)
 (T/('tl-outside-inventory-progress-'+h+'-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
 if p.returncode:print(h,'ERROR',p.stderr[-500:],flush=True);return
 x=json.loads(p.stdout);r=x['payload/result.json'];q=x['payload/progress.json']
 print(json.dumps(dict(host=h,free_GiB=round(x['free_bytes']/2**30,2),progress=q,result=r if not r else {k:v for k,v in r.items()if k!='file_types'},failure=x['payload/failure.json'],log=x['controller.log']if not q else None)),flush=True)
with concurrent.futures.ThreadPoolExecutor(6)as pool:list(pool.map(one,configs))
