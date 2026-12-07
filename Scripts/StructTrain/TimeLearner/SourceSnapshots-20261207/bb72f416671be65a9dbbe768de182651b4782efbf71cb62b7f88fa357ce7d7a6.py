from pathlib import Path
import sys,os,json,shutil,subprocess,hashlib
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/Nmsdk')
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path('/home/user/Nmsdk-experiments/Algorithm-matrix-reader-publication-fr426');out.mkdir()
reader=Path('/home/user/Nmsdk-experiments/Algorithm-matrix-independent-fr424')
controls=Path('/home/user/Nmsdk-experiments/Algorithm-matrix-captured-controls-fr424')
nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
assert (nas/'archive.root.json').is_file()
assert load(reader/'terminal.json')['execution']=='completed'
assert load(reader/'analysis.json')['all_primary_members']==4620
owner=load(reader/'owner.json')
try:
 stat=Path('/proc',str(owner['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]
 assert stat!=str(owner['start_ticks']),'original_reader_still_running'
except FileNotFoundError:pass
assert subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()=='07f686622717720ba829aa5641f0c910b11abbc3'
assert not subprocess.check_output(['git','-C',str(controls),'status','--porcelain']).strip()
for name in ['.gitattributes','reader.py','request.json']:
 assert (controls/name).read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name])
assert (controls/'.gitattributes').read_bytes()==b'* -text\n'
for stage in ['before','after']:
 records=load(reader/(stage+'-loaded-files.json'));assert len(records)==16
 for record in records:
  observed=file_record(reader/'actual-reader-loaded-bytes'/record['sha256'])
  assert (observed['size'],observed['sha256'])==(record['size'],record['sha256'])
files={}
for p in reader.rglob('*'):
 relative=p.relative_to(reader)
 if p.is_file()and not any(part in ('restored','package')for part in relative.parts):files['reader/'+relative.as_posix()]=p
for name in ['.gitattributes','reader.py','request.json']:files['controls/'+name]=controls/name
bundle=out/'controls.bundle';subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True)
files['controls.bundle']=bundle
for name in ['analysis.json','terminal.json','owner.json']:
 p=Path('/home/user/Nmsdk-experiments/Algorithm-matrix-independent-fr422')/name
 files['earlier-reader-without-native-capture/'+name]=p
for name in ['Algorithm-matrix-worker4-combined432-primary-fr418.json','Algorithm-matrix-worker4-isolated14-primary-fr418.json']:
 files['source-catalogs/'+name]=nas/'experiments/2026-11-27'/name
write(out/'scope.json',dict(kind='timelearner_matrix_reader_archive_scope',schema_version=1,primary_members_read=4620,original_tests=432,original_failed=24,isolated_manual_passed=14,recognition_preconditions_unresolved=10,actual_reader_loaded_files_before=16,actual_reader_loaded_files_after=16,reader_capture_scope='point_in_time_before_and_after_not_lifetime',reader_controls_commit='07f686622717720ba829aa5641f0c910b11abbc3',reader_source_commit_observed_after='109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52',source_before_snapshot_not_captured=True,native_tests_not_repeated=True,scientific_verdict=None))
files['scope.json']=out/'scope.json';files['publisher.py']=Path(__file__)
packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
stage=nas/'operations/timelearner/Algorithm-matrix-reader-publication-fr426';stage.mkdir()
records={}
for name in ['bundle.json','primary.tar.xz']:
 source=out/'packed'/name;target=stage/name;shutil.copyfile(source,target)
 expected=file_record(source);assert target.stat().st_size==expected['size']
 digest=hashlib.sha256()
 with target.open('rb')as stream:
  for block in iter(lambda:stream.read(1024**2),b''):digest.update(block)
 assert digest.hexdigest()==expected['sha256'];records[name]=expected
request=dict(kind='timelearner_matrix_reader_publication_request',schema_version=1,objects=records,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],scope=load(out/'scope.json'))
write(stage/'request.json',request);assert load(stage/'request.json')==request
write(out/'terminal.json',dict(execution='completed',staging=str(stage),members=len(packed['members']),primary_bytes=packed['archive_bytes'],scientific_verdict=None))
print(json.dumps(load(out/'terminal.json')))
