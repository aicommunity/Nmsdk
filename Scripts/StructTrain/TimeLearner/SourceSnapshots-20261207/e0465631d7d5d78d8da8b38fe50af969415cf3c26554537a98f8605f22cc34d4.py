from pathlib import Path
import sys,json,subprocess,hashlib,socket
b=Path('/home/user/timelearner-refactor');actor=b/'source-archive-budget-verified-a2';sha='fce044eab6df1f7bc25356cf47fef5ef65e704b7';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.closed_primary_bundle import validate_manifest,verify_sources
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request
names=['s10-single-complete-sweep-branch-elder-a3','s10-single-complete-sweep-branch-elder-a3-controller'];s=snapshot(b/'readbacks',names);roots=[];units=[]
for name in names:
 d=b/'readbacks'/name;roots.append(dict(directory=str(d),prefix=name,files={n:{k:r[k] for k in ('bytes','sha256')} for n,r in s['regular'][name].items()},links=s['links'][name]))
 for p in d.rglob('owned-unit.json'):
  state=inspect(p.parent);assert state['all_processes_closed'];units.append(dict(directory=str(p.parent),binding=state['binding']))
manifest=dict(kind='timelearner_closed_primary_bundle',schema_version=1,base=str(b),roots=roots,closed_units=units,bounds=dict(maximum_file_bytes=2*1024**3,maximum_total_bytes=8*1024**3,maximum_archive_bytes=512*1024**2),scientific_verdict=None);validate_manifest(manifest);verify_sources(manifest)
name='s11-single-sweep-interrupted-primary-elder-a2';repo=b/'requests/single-sweep-interrupted-primary-a2';d=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/ElderSingleSweepInterruptedPrimaryA2-20261118';d.mkdir(parents=True,exist_ok=False)
(d/'collection-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=sha,limits=dict(memory_bytes=2*1024**3,tasks=32,maximum_wall_seconds=7200),disk=dict(minimum_free_bytes=512*1024**2,maximum_output_bytes=512*1024**2),operation=dict(kind='closed-primary-bundle',manifest=dict(path=str(d/'collection-manifest.json'),sha256=hashlib.sha256((d/'collection-manifest.json').read_bytes()).hexdigest())));validate_request(request);(d/'request.json').write_text(json.dumps(request,indent=2)+'\n');(d/'PLAN.ru.md').write_text('Lossless full raw primary of original Elder single-sweep job interrupted during export by declared1.5GiB output cap. Original supervisor error owned_native_disk_budget, all units closed and lease released. Keep complete or partial source files, all renamed native trial packets/CSV, inputs and all negative closure/result receipts unchanged; collection certifies bytes only. No complete training result, final model validity, native export completion or science acceptance inferred. Do not rerun Train. New collector2GiB memory,512MiB disk output ceiling and512MiB free floor; archive full sources before deciding recovery. Subsequent publication uses mounted authoritative M40 archive; original source remains untouched.\n')
operator=sys.stdin.buffer.read(65537);assert 0<len(operator)<=65536;(d/'prepare.py').write_bytes(operator)
(d/'.gitattributes').write_text('* -text\n');subprocess.run(['git','init','-q',str(repo)],check=True)
for k,v in [('user.name','TimeLearner Agent'),('user.email','timelearner@local')]:subprocess.run(['git','-C',str(repo),'config',k,v],check=True)
subprocess.run(['git','-C',str(repo),'add','-f','.'],check=True);subprocess.run(['git','-C',str(repo),'-c','gc.auto=0','commit','-qm','Inventory interrupted Elder export with every original byte and negative controller closure'],check=True)
print(json.dumps(dict(job=name,request=str(d/'request.json'),controls=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip(),roots=len(roots),closed_units=len(units),regular_files=sum(len(r['files']) for r in roots),expanded_bytes=sum(row['bytes'] for r in roots for row in r['files'].values()),started=False)))
