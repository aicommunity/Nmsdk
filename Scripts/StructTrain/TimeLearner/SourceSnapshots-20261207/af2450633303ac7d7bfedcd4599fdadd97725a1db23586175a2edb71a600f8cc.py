from pathlib import Path
import os,sys,json,subprocess,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path('/home/user/Nmsdk-operators/shared-archive-fr413');sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir()
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.runtime import file_record
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
try:
 native=Path('/home/user/Nmsdk-experiments/matrix436-independent-fr501');analysis=load(native/'analysis.json');assert load(native/'terminal.json')['validity']=='valid'and analysis['members']==4458 and analysis['passed']==430 and analysis['failed']==6
 assert load(native/'source-before.json')==load(native/'source-after.json');files={p.relative_to(native).as_posix():p for p in native.rglob('*')if p.is_file()and not any(part in ['restored','bundle','original-controls.git']for part in p.relative_to(native).parts)and p!=native/'worker.log'}
 controls=Path('/home/user/Nmsdk-experiments/matrix436-independent-controls-fr501');assert subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()=='b7bf79a3402bcef3616d8bba0291cabd55622e36'
 for part in subprocess.check_output(['git','-C',str(controls),'ls-files','-z']).split(b'\0'):
  if part:
   name=part.decode();assert(controls/name).read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name]);files['controls/'+name]=controls/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle;files['publisher.py']=c/'worker.py';files['publisher-request.json']=c/'request.json'
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');catalog=dict(kind='actual_matrix436_independent_full_reader_evidence',schema_version=1,objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],analysis=analysis,controls_commit='b7bf79a3402bcef3616d8bba0291cabd55622e36',acceptance_on_M40_pending=True,new_native_computation=False,scientific_verdict=None);p=nas/'experiments/2026-11-27/Native-matrix436-independent-evidence-fr509.json';assert not p.exists();write(p,catalog);write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=file_record(p),members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
