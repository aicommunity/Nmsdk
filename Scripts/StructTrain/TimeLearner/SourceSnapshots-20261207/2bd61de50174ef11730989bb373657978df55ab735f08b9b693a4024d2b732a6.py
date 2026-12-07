from pathlib import Path
import os, sys, json, subprocess, base64, concurrent.futures
T=Path(os.environ['TEMP']).resolve()
R=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-storage-maintenance/nmsdk-git')
BASE={11:'/home/user/timelearner-refactor',17:'/media/user/Data/TimeLearnerRefactor',12:'/home/user/Nmsdk-experiments',4:'/home/user/Nmsdk-experiments',8:'D:/Projects/TimeLearnerWorker',14:'C:/Projects/TimeLearnerWorker'}
PY={8:'C:/Python313/python.exe',14:'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'}
def remote(h,code,timeout=60,raw=None):
    compile(code,'remote','exec')
    cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=3']
    if h!=12:cmd+=['-J','user@10.245.1.12']
    cmd+=['user@10.245.1.'+str(h)]
    if raw is None:
        cmd += ['"'+PY.get(h,'python3')+'" -X utf8 -B -']
        raw=code.encode()
    else:
        cmd += ['"'+PY.get(h,'python3')+'" -B -c "exec(bytes.fromhex(\''+code.encode().hex()+'\'))"']
    q=subprocess.run(cmd,input=raw,capture_output=True,timeout=timeout)
    result=dict(returncode=q.returncode,stdout=q.stdout.decode('utf-8',errors='replace'),stderr=q.stderr.decode('utf-8',errors='replace'))
    if q.returncode:raise RuntimeError(json.dumps(dict(host=h,**result),ensure_ascii=False)[-7000:])
    try:return json.loads(result['stdout'])
    except ValueError:return result
def save(name,value):
    p=T/name
    with p.open('w',encoding='utf-8')as f:json.dump(value,f,ensure_ascii=False,indent=2)
    return p
def launch(h,actor,output,code,role,*,memory=2*1024**3,wall=86400):
    compile(code,'worker','exec')
    s='''from pathlib import Path
import sys,base64,json,subprocess
A=Path(ACTOR);O=Path(OUTPUT);O.mkdir(parents=True,exist_ok=False)
code=base64.b64decode(CODE);compile(code,str(O/'worker.py'),'exec');(O/'worker.py').write_bytes(code)
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import start
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
revision=subprocess.check_output(['git','-C',str(A),'rev-parse','HEAD']).decode().strip()
runtime=dict(schema_version=2,source_closure=dict(kind=ROLE,commit=revision),executable=file_record(Path(sys.executable)),app_ini=file_record(O/'worker.py'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role=ROLE,native_experiments=False))
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
binding=start(runtime,['-B',str(O/'worker.py')],str(A),O/'contained',memory_bytes=MEMORY,tasks=32,maximum_wall_seconds=WALL)
print(json.dumps(dict(output=str(O),binding=binding)))
'''
    for k,v in [('ACTOR',actor),('OUTPUT',output),('ROLE',role),('MEMORY',memory),('WALL',wall),('CODE',base64.b64encode(code.encode()).decode())]:s=s.replace(k,repr(v))
    return remote(h,s)
