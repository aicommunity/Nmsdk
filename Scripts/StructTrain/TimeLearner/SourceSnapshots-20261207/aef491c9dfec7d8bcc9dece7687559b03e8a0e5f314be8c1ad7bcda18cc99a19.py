from pathlib import Path
import sys,os,json,subprocess,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir()
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 base=Path('/home/user/timelearner-refactor');native=base/'readbacks/linux-recognition-owner-fr475';inputs=base/'readbacks/linux-recognition-owner-fr475-inputs';controls=base/'requests/linux-recognition-owner-fr475';t=load(native/'terminal.json');assert t['execution']=='completed'and t['validity']=='valid'and t['observations']==16 and t['all_full_responses_preserved']
 before=_source_snapshot(source,'feb18fe2f17bc4616938a0187b848607ed58a7dc');assert load(native/'source-before.json')==load(native/'source-after.json')and load(native/'sdk-before.json')==load(native/'sdk-after.json');tests=load(native/'unit-tests.json');assert tests['tests_run']==4 and not tests['failures']and not tests['errors']and not tests['skipped']
 for topology in ['Classic','Branch']:
  assert inspect(native/topology/'run/process/contained')['all_processes_closed']
  for r in load(native/topology/'run/process/loaded-files.json'):
   a=file_record(native/'actual-native-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 files={}
 for label,folder in [('output',native),('inputs',inputs),('controls',controls),('publisher-controls',c)]:
  for p in folder.rglob('*'):
   rel=p.relative_to(folder)
   if p.is_file()and '.git'not in rel.parts:files[label+'/'+rel.as_posix()]=p
  if 'controls'in label:
   for item in subprocess.check_output(['git','-C',str(folder),'ls-files','-z']).split(b'\0'):
    if item:
     name=item.decode();assert(folder/name).read_bytes()==subprocess.check_output(['git','-C',str(folder),'show','HEAD:'+name])
   bundle=out/(label+'.bundle');subprocess.run(['git','-C',str(folder),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files[label+'.bundle']=bundle
 assert before==_source_snapshot(source,'feb18fe2f17bc4616938a0187b848607ed58a7dc');write(out/'source-snapshot.json',before);files['publisher/source-snapshot.json']=out/'source-snapshot.json';packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');catalog=dict(kind='actual_Linux_Classic_Branch_owner4_and_replay16_primary',schema_version=1,objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],original_controls_commit=subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip(),source_commit='feb18fe2f17bc4616938a0187b848607ed58a7dc',unit_tests=4,observations=16,all_full_responses_preserved=True,source_and_SDK_unchanged=True,native_loaded_bytes_verified=True,new_Train=False,new_calibration=False,independent_primary_readback_pending=True,scientific_verdict=None);p=nas/'experiments/2026-11-27/Linux-owner4-replay16-primary-fr512.json';assert not p.exists();write(p,catalog);write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=file_record(p),members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
