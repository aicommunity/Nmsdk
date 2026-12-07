from pathlib import Path
import os,sys,json,subprocess,hashlib,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(R),str(T)]
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from tl_remote_api_20261130 import control_dispatch
job='M40-ClassicNs-cadence32-local-SomaLT-gallery-20261202-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir()
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();B='/media/user/Data/TimeLearnerRefactor';A=B+'/operators/local-gallery-'+head[:12]+'-20261202'
projection=build_projection(R,head,['Scripts/'],D/'actor.pack');projection['pack']['path']='actor.pack';(D/'actor-projection.json').write_text(json.dumps(projection,indent=2)+'\n','utf8')
receiver=T/'M40-Ns32-local-gallery-offline-receiver-20261202-r2';assert not receiver.exists();receipt=restore_repository(receiver,projection,D)
(D/'git_source_restore.py').write_bytes((R/'Scripts/StructTrain/TimeLearner/git_source_restore.py').read_bytes())
old=T/'Jump12-ClassicRs-balanced-long16-independent-reader-20261202-r2-controls';worker=(old/'worker.py').read_text('utf8')
worker=worker.replace("from Scripts.StructTrain.TimeLearner.linux_closed_catalogue_reader import run","from Scripts.StructTrain.TimeLearner.linux_data2_cadence_gallery import run")
worker=worker.replace(" run(Q)"," sys.path.insert(0,q['plotting_site']);os.environ['MPLCONFIGDIR']=str(P/'mpl-config');import matplotlib;matplotlib.use('Agg');from matplotlib.backends.backend_agg import FigureCanvasAgg\n write(P/'plotting-preflight.json',dict(matplotlib_version=matplotlib.__version__,backend=matplotlib.get_backend(),python=sys.version,plotting_site=q['plotting_site']))\n run(Q)")
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
source=json.loads((T/'tl-Worker4-Ns32-independent-reader-dispatch-20261202.json').read_bytes())['request']
q=dict(kind='timelearner_Data2_closed32_independent_gallery',schema_version=4,base=B,job_id=job,unit='timelearner-'+job,
 actor=A,actor_commit=head,bootstrap_actor=B+'/operators/split-output-archive-55405cc0632a-20261202-r2',
 memory_bytes=4*1024**3,maximum_local_bytes=32*1024**2,maximum_cache_bytes=16*1024**3,maximum_gallery_bytes=4*1024**3,
 output_root='/home/user/TimeLearnerCadenceOutputs',output_registry='resource-reservations-cadence-os.sqlite3',
 maximum_output_bytes=16*1024**3,controller_disk_bytes=32*1024**2,minimum_controller_free_bytes=8*1024**3,minimum_output_free_bytes=32*1024**3,
 data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',
 catalogue=source['catalogue'],catalogue_relative_path=source['catalogue_relative_path'],restoration_compatibility='retain-regular-glog-aliases-v1',
 plotting_site=B+'/plot-venv-a1/lib/python3.12/site-packages',preparation_maximum_bytes=64*1024**2,expected_contract_tests=13,offline_actor_restore=receipt,new_Native_calls=0)
q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name!='worker.py'}
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('17',B,job,D,memory=q['memory_bytes'],wall=36000,transport_timeout=160,cpu_quota_percent=100)
(T/'tl-M40-Ns32-local-gallery-dispatch-20261202-r2.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,actor=head,launch=launch,expected_contract_tests=13,new_Native_calls=0)))
