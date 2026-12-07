from pathlib import Path
import sys,os,json,shutil,subprocess,hashlib
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk')
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path('/home/user/Nmsdk-experiments/Branch-reader-publication-fr446');out.mkdir()
reader=Path('/home/user/Nmsdk-experiments/Branch-count24-and-negative10-independent-fr441');controls=Path('/home/user/Nmsdk-experiments/Branch-count24-and-negative10-controls-fr441');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
assert load(reader/'terminal.json')['execution']=='completed'
analysis=load(reader/'analysis.json');assert analysis['all_primary_members']==2082
assert load(reader/'source-before.json')==load(reader/'source-after.json')
owner=load(reader/'owner.json')
try:assert Path('/proc',str(owner['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']),'original_reader_still_running'
except FileNotFoundError:pass
assert subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()=='92b33a11fb6d20f4caeae2e4177618d1ac6e4960'
assert not subprocess.check_output(['git','-C',str(controls),'status','--porcelain']).strip()
for name in ['.gitattributes','reader.py','request.json']:assert (controls/name).read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name])
assert (controls/'.gitattributes').read_bytes()==b'* -text\n'
counts={}
for stage in ['before','after']:
 records=load(reader/(stage+'-loaded-files.json'));assert records;counts[stage]=len(records)
 for record in records:
  observed=file_record(reader/'actual-reader-loaded-bytes'/record['sha256']);assert(observed['size'],observed['sha256'])==(record['size'],record['sha256'])
files={}
for p in reader.rglob('*'):
 relative=p.relative_to(reader)
 if p.is_file()and not any(part in ('restored','package')for part in relative.parts):files['reader/'+relative.as_posix()]=p
for name in ['.gitattributes','reader.py','request.json']:files['controls/'+name]=controls/name
bundle=out/'controls.bundle';subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle
for name in ['Elder-Branch-Count24-closed-primary-fr440.json','Algorithm-matrix-worker4-isolated10-primary-fr433.json']:files['source-catalogs/'+name]=nas/'experiments/2026-11-27'/name
scope=dict(kind='timelearner_Branch_and_negative10_reader_archive_scope',schema_version=1,primary_members_read=2082,Branch_members=1442,negative10_members=640,actual_reader_loaded_files=counts,reader_capture_scope='point_in_time_before_and_after_not_lifetime',reader_controls_commit='92b33a11fb6d20f4caeae2e4177618d1ac6e4960',source_before_and_after_match=True,native_tests_and_training_not_repeated=True,scientific_verdict=None)
write(out/'scope.json',scope);files['scope.json']=out/'scope.json';files['publisher.py']=Path(__file__)
packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
stage=nas/'operations/timelearner/Branch-reader-publication-fr446';stage.mkdir();records={}
for name in ['bundle.json','primary.tar.xz']:
 source=out/'packed'/name;target=stage/name;shutil.copyfile(source,target);expected=file_record(source);digest=hashlib.sha256()
 with target.open('rb')as stream:
  for block in iter(lambda:stream.read(1024**2),b''):digest.update(block)
 assert target.stat().st_size==expected['size']and digest.hexdigest()==expected['sha256'];records[name]=expected
write(stage/'request.json',dict(kind='timelearner_Branch_reader_publication_request',schema_version=1,objects=records,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],scope=scope));assert load(stage/'request.json')['scope']==scope
write(out/'terminal.json',dict(execution='completed',staging=str(stage),members=len(packed['members']),primary_bytes=packed['archive_bytes'],scientific_verdict=None));print(json.dumps(load(out/'terminal.json')))
