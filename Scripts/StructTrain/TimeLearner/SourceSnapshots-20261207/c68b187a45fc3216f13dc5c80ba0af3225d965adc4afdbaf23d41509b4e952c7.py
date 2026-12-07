from pathlib import Path
import os,sys,json,subprocess,shutil,traceback,hashlib
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());sys.path.insert(0,q['source']);out=Path(q['output']);out.mkdir()
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
try:
 files={};rows=[]
 for row in q['cohorts']:
  native=Path(row['output']);controls=Path(row['controls']);terminal=load(native/'terminal.json');analysis=load(native/'analysis.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['members']==row['members']and analysis['kind']==row['kind'];assert load(native/'source-before.json')==load(native/'source-after.json');z=load(native/'owner.json')
  try:live=Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(z['start_ticks'])
  except OSError:live=False
  assert not live
  for p in native.rglob('*'):
   rel=p.relative_to(native)
   if p.is_file()and p!=native/'worker.log'and not any(x in ['package','restored','primary','gallery']or x.endswith('.git')for x in rel.parts):files[row['label']+'/'+rel.as_posix()]=p
  for phase in ['primary','gallery']:
   p=native/phase/'restoration.json'
   if p.is_file():files[row['label']+'/'+phase+'/restoration.json']=p
  assert subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()==row['controls_commit']
  for item in subprocess.check_output(['git','-C',str(controls),'ls-files','-z']).split(b'\0'):
   if item:
    name=item.decode();assert(controls/name).read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name]);files[row['label']+'/controls/'+name]=controls/name
  bundle=out/(row['label']+'-controls.bundle');subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files[row['label']+'/controls.bundle']=bundle;rows.append(dict(label=row['label'],controls_commit=row['controls_commit'],analysis=analysis,members_read=row['members']))
 files['publisher.py']=c/'worker.py';files['publisher-request.json']=c/'request.json';packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');catalog=dict(kind='actual_closed_independent_reader_evidence',schema_version=1,objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],rows=rows,acceptance_on_M40_pending=True,new_model_calculation=False,scientific_verdict=None);target=nas/q['catalog'];assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',members=len(packed['members']),catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
