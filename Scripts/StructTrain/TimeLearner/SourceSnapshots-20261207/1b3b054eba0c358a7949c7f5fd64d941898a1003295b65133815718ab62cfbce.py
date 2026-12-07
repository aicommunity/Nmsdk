from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
r=json.loads((T/'tl-last-Classic-primary-recovered-r3-20261205.json').read_bytes())['terminal.json'];assert r['execution']=='completed'
job='Worker4-final-ClassicNs-Fast3-direct-DATA4-independent24-gallery48-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir();w=(T/'tl_final_ClassicNsFast_evaluation_reader_worker_20261205.py').read_text('utf8')
w=w.replace("deps(cat['source_dependencies']);guard()","deps(cat['source_dependencies']);deps(q['extra_dependencies']);guard()")
w=w.replace("context_title='Независимые дендриты · число синапсов · '+x['id']","context_title='Независимые дендриты · число синапсов · '+{'baseline':'исходный порог','confirmation':'подтверждение порога','frozen-test':'фиксированная проверка'}[x['id']]")
ast.parse(w,feature_version=(3,10));(C/'worker.py').write_text(w,'utf8')
source=json.loads((R/'Docs/StructTrain/TimeLearner/FinalScientificTenthColdNativeAdmission-20261205.json').read_bytes())
q=dict(job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/profile-science-7940aa3bbc24-exact-20261204',actor_commit='b2d52260cf6a5ca1f2065a961424c8129088e785',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',data_registry='/home/user/Nmsdk-experiments/closed-cadence-data2-volume-20261201.sqlite3',catalogue=r['catalogue'],catalogue_relative_path='experiments/2026-12-05/Jump12-final-ClassicNs-Fast3-DATA4-diagnostic24-primary-20261205-r1.json',extra_dependencies=dict(evaluation_runtime_archive=source['runtime_export_archive'],source_primary_recovery_receipt=r['recovery_receipt']),matplotlib_libs='/home/user/Nmsdk-tools/plot-runtime-fr4/venv/lib/python3.10/site-packages',worker_sha256=hashlib.sha256((C/'worker.py').read_bytes()).hexdigest(),new_Native_calls=0,new_Train=False)
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
s='''from pathlib import Path
import json,sys,shutil
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/profile-science-7940aa3bbc24-exact-20261204'));sys.path.insert(0,'/home/user/Nmsdk-tools/plot-runtime-fr4/venv/lib/python3.10/site-packages')
import matplotlib;matplotlib.use('Agg')
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
print(json.dumps(dict(main=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect()['available'],data2=Reservations.open_existing(B/'closed-cadence-data2-volume-20261201.sqlite3').inspect()['available'],local_free=shutil.disk_usage(B).free,data_free=shutil.disk_usage('/mnt/disk2tb/Nmsdk-StructTrainExpData').free,matplotlib=matplotlib.__version__)))
'''
pre=remote('last-Classic-independent24-preflight','4',s);assert pre['main']['slots']>=1 and pre['main']['memory_bytes']>=8*1024**3 and pre['data2']['disk_bytes']>=6*1024**3
v=control_dispatch('4',q['base'],job,C,memory=8*1024**3,wall=7400);(T/'tl-last-Classic-independent24-launch-20261205.json').write_text(json.dumps(dict(request=q,preflight=pre,launch=v),indent=2),'utf8');print(json.dumps(dict(job=job,preflight=pre,launch=v)))
