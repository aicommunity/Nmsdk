from pathlib import Path
import sys,os,json,hashlib,subprocess,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
proof=json.loads((T/'tl-core12-Win14-reader-current-20261203.json').read_bytes());assert proof['terminal']['execution']=='completed' and proof['owner_identity_live']is False
packages=proof['terminal']['prepared_model_packages'];assert len(packages)==12
admission=json.loads((T/'tl-core12-receipt-and-gallery-admission-20261203.json').read_bytes());assert admission['ledgers']['resource-reservations.sqlite3']['reserved']['slots']==0
pre=json.loads((T/'tl-M40-prepared-BranchNs32-renderer-admission-20261203.json').read_bytes());B='/media/user/Data/TimeLearnerRefactor';origin=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
def blob(path):
 b=subprocess.check_output(['git','-C',str(R),'show',origin+':'+path]);ast.parse(b);return b
worker=blob('Scripts/StructTrain/TimeLearner/linux_prepared_gallery_renderer.py');renderer=blob('Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py')
requests=[]
for package in packages:
 slug=package['case_id'].lower();job='m40-core12-'+slug+'-gallery-20261203'
 q=dict(kind='timelearner_prepared_gallery_renderer',schema_version=1,base=B,actor=pre['actor'],actor_commit='55405cc0632a9158b67646716aba51eafe2717a5',job_id=job,unit='timelearner-'+job,output_root='/home/user/TimeLearnerCadenceOutputs',output_registry='resource-reservations-cadence-os.sqlite3',worker_sha256=hashlib.sha256(worker).hexdigest(),renderer_sha256=hashlib.sha256(renderer).hexdigest(),source_commit=origin,memory_bytes=4*1024**3,controller_disk_bytes=8*1024**2,minimum_controller_free_bytes=8*1024**3,maximum_output_bytes=4*1024**3,minimum_output_free_bytes=32*1024**3,maximum_wall_seconds=21600,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',catalogue=package['catalogue'],expected_observations=16,plotting_site=pre['plotting_site'],new_Native_calls=0)
 requests.append(dict(case_id=package['case_id'],request=q,state='declared_not_started'))
dictdoc=dict(kind='timelearner_core12_finite_gallery_declaration',schema_version=1,source_reader='Core12IndependentReader-20261203.json',source_reader_record=proof['terminal']['reader'],declared_cases=12,observations=192,expected_Soma_and_LT_figure_sets=384,source_code_commit=origin,cases=requests,execution_policy='One real Main reservation at a time; no shadow pools and no new Native',whole_plan_complete=False)
p=R/'Docs/StructTrain/TimeLearner/Core12GalleryDeclaration-20261203.json';assert not p.exists();p.write_text(json.dumps(dictdoc,ensure_ascii=False,indent=2)+'\n','utf8')
selected=next(r for r in requests if r['case_id']=='Classic-Ns-Gen');q=selected['request'];D=T/(q['job_id']+'-controls');assert not D.exists();D.mkdir();(D/'worker.py').write_bytes(worker);(D/'renderer.py').write_bytes(renderer);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');launch=control_dispatch('17',B,q['job_id'],D,memory=q['memory_bytes'],wall=q['maximum_wall_seconds'],transport_timeout=55,cpu_quota_percent=200);selected.update(state='dispatched',dispatch=launch);p.write_text(json.dumps(dictdoc,ensure_ascii=False,indent=2)+'\n','utf8');(T/'tl-core12-first-gallery-dispatch-20261203.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(launch))
