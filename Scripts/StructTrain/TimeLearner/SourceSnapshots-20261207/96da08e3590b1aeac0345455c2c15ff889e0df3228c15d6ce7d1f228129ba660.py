from pathlib import Path
import sys,json,os,datetime,traceback
sys.dont_write_bytecode=True;b=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,str(b/'source-native-closing-admission-m40-fp1'));a=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');out=a/'operations/timelearner/Classic-repaired-q3-primary-fp36';log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 stat=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=stat[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));from Scripts.StructTrain.TimeLearner.contained_process import inspect
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
 from Scripts.StructTrain.TimeLearner.external_archive import store
 name='classic-fresh-selection-q3-m40-ez17';case=b/'readbacks'/name;controller=b/'readbacks'/(name+'-controller');terminal=json.loads((case/'terminal.json').read_bytes());assert terminal['job_sha256']=='02aa0843b2b4f116fb926d0f583853866e2455ea3ff4cb8ed8d5305c4dc26ae7'and terminal['native_execution_sha256']=='12f41faa54c1be6a833210d101fb33f7e3404102b742df92f51f873e97dcd35f';states={}
 for label,root in [('supervisor',controller)]+[(phase,case/phase)for phase in ['preflight','factor-preflight','train']]:
  state=inspect(root/'process/contained');assert state['all_processes_closed'];states[label]=state
 write(out/'source-closure.json',states);sources={'source-closure.json':out/'source-closure.json','producer.py':Path(__file__)};roots={'training-result':case,'training-controller':controller,'training-request':b/'requests'/name}
 aliases=[];allowed={'training-result/'+phase+'/native.events-log/EventsLog/NeuroModeler.INFO'for phase in ['preflight','factor-preflight','train']}
 for label,root in roots.items():
  assert root.resolve(strict=True)==root
  for f in root.rglob('*'):
   logical=label+'/'+f.relative_to(root).as_posix()
   if f.is_symlink():
    target=f.resolve(strict=True);assert logical in allowed and f.is_file()and target.parent==f.parent and target.is_relative_to(root)and not target.is_symlink();aliases.append(dict(path=logical,original_link=str(f.readlink()),resolved=file_record(target),archived_as_regular_bytes=True));sources[logical]=target
   elif f.is_file():sources[logical]=f
 assert {r['path']for r in aliases}==allowed;write(out/'glog-aliases.json',aliases);sources['glog-aliases.json']=out/'glog-aliases.json';sources['prior-fp32-failure.json']=a/'operations/timelearner/Classic-repaired-q3-primary-fp32/failure.json'
 packed=create_native_bundle(sources,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']};record=dict(kind='timelearner_closed_repaired_q3_collected_primary_catalog',schema_version=1,original_job=name,job_sha256=terminal['job_sha256'],native_execution_sha256=terminal['native_execution_sha256'],objects=objects,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],all_original_groups_closed=True,full_primary_audit_complete=False,training_certificate_verified=False,recognition_not_measured=True,scientific_verdict=None);catalog=a/'experiments/2026-11-26/Classic-repaired-q3-collected-primary-fp36.json';write(catalog,record);write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],full_primary_audit_complete=False));print(json.dumps(dict(catalog=file_record(catalog),members=len(packed['members']))))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
