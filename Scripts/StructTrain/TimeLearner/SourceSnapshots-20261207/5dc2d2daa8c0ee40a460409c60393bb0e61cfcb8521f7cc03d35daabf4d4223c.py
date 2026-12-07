from pathlib import Path
import os,subprocess,json,concurrent.futures,base64
T=Path(os.environ['TEMP']);body=(T/'tl_linux_tree_pack_worker_20261206.py').read_text(encoding='utf8')
S=r'''
from pathlib import Path
import sys,subprocess,json,base64
cfg=CONFIG;B=Path(cfg['base']);A=Path(cfg['actor']);O=Path(cfg['output']);O.mkdir()
code=base64.b64decode(CODE).decode();compile(code,str(O/'worker.py'),'exec');(O/'worker.py').write_text(code,encoding='utf8')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import start
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
runtime=dict(schema_version=2,source_closure=dict(kind='Linux_closed_result_consolidation',commit='922739fc76e9348ed6a8b7ca441b0a2900bcaa57'),executable=file_record(Path(sys.executable)),app_ini=file_record(O/'worker.py'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='closed-result-consolidation',native_experiments=False))
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
binding=start(runtime,['-B',str(O/'worker.py')],str(A),O/'contained',memory_bytes=2*1024**3,tasks=32,maximum_wall_seconds=86400)
print(json.dumps(dict(output=str(O),binding=binding)))
'''
def one(h):
 b='/home/user/Nmsdk-experiments'
 cfg=dict(host=h,base=b,actor=b+'/operators/data4-storage-922739fc76e9-20261206',output=b+'/maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a1',floor=(32 if h=='12'else 8)*1024**3,output_budget=(8 if h=='12'else 16)*1024**3,result_parents=[b+'/readbacks','/home/user/TimeLearnerCadenceOutputs'],whole_trees=['/home/user/Nmsdk/Bin/Configs/SpikeSamples/StructTrain'])
 if h=='12':cfg['result_parents'].append('/home/user/timelearner-refactor/readbacks')
 else:cfg['result_parents']+=['/mnt/disk2tb/Nmsdk-StructTrainExpData/'+n for n in ('experiments','cache','workspaces','retained','probes')]
 code='CFG='+repr(cfg)+'\n'+body;compile(code,'worker','exec')
 s=S.replace('CONFIG',repr(cfg)).replace('CODE',repr(base64.b64encode(code.encode()).decode()));compile(s,'bootstrap','exec')
 a=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8']
 if h!='12':a+=['-J','user@10.245.1.12']
 a+=['user@10.245.1.'+h,'python3 -B -']
 p=subprocess.run(a,input=s,capture_output=True,text=True,timeout=60)
 (T/f'tl-Linux-result-consolidation-launch-{h}-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
 print(h,p.returncode,p.stdout[-1500:],p.stderr[-1400:],flush=True)
with concurrent.futures.ThreadPoolExecutor(2)as pool:list(pool.map(one,['12','4']))
