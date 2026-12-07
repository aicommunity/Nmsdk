from pathlib import Path
import os,sys,json,subprocess,hashlib,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T))
from tl_remote_api_20261130 import control_dispatch
pre=json.loads((T/'tl-Worker4-Ns32-reader-preflight-20261202.json').read_bytes())
assert pre['reserved']==dict(slots=0,memory_bytes=0,disk_bytes=0)
job='Worker4-ClassicNs-cadence32-independent-reader-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
name='Scripts/StructTrain/TimeLearner/linux_closed_catalogue_reader.py'
blob=subprocess.check_output(['git','-C',str(R),'rev-parse',head+':'+name],text=True).strip()
raw=subprocess.check_output(['git','-C',str(R),'show',head+':'+name]);(D/'reader-module.py').write_bytes(raw)
worker="""from pathlib import Path
import importlib.util,json,sys
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
sys.path.insert(0,q['actor'])
import Scripts.StructTrain.TimeLearner
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_catalogue_reader_run',C/'reader-module.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.run(C/'request.json')
"""
ast.parse(raw.decode('utf8'),feature_version=(3,10));ast.parse(worker,feature_version=(3,10))
(D/'worker.py').write_text(worker,'utf8')
B='/home/user/Nmsdk-experiments';C=B+'/requests/'+job
q=dict(kind='timelearner_closed_catalogue_independent_reader',schema_version=1,base=B,job_id=job,unit='timelearner-'+job,
    actor=B+'/operators/cadence32-archive-7817e37324aa-20261202',actor_commit=pre['actor_commit'],
    reader_module=dict(path=C+'/reader-module.py',size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
    production_module_source=dict(repository='https://github.com/aicommunity/Nmsdk.git',commit=head,path=name,git_blob=blob),
    worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),
    memory_bytes=4*1024**3,maximum_output_bytes=16*1024**3,minimum_free_bytes=32*1024**3,
    data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',
    archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',
    catalogue=dict(kind='nmsdk_structtrain_external_object',schema_version=1,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',
        object='objects/sha256/08/085c2ad84355dc24d2d9c13ee07df73e03f189e3d307df8e5b0bb58cc8de6f89',
        sha256='085c2ad84355dc24d2d9c13ee07df73e03f189e3d307df8e5b0bb58cc8de6f89',bytes=43140),
    catalogue_relative_path='experiments/2026-12-02/Worker4-ClassicNs-cadence32-primary-Data2-20261202.json',
    expected_case_ids=[f'{cadence}-r{i}-{policy}'for cadence in ('long','short')for i in range(8)for policy in ('reset','preserve')],
    restoration_compatibility='retain-regular-glog-aliases-v1',new_Native_calls=0,figures_requested=False)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('4',B,job,D,memory=q['memory_bytes'],wall=21600,transport_timeout=55,cpu_quota_percent=100)
value=dict(request=q,launch=launch)
(T/'tl-Worker4-Ns32-independent-reader-dispatch-20261202.json').write_text(json.dumps(value,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,root_module_commit=head,control=launch,new_Native_calls=0)))
