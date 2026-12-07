from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,traceback,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
def load(p):return json.loads(p.read_bytes())
def write(p,z):p.write_bytes((json.dumps(z,indent=2,allow_nan=False)+'\n').encode())
def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args])
def control(root,commit):
 bare=out/(root.name+'-controls.git');subprocess.run(['git','init','--bare',str(bare)],check=True,capture_output=True);subprocess.run(['git','-C',str(bare),'fetch',str(root/'controls.bundle'),'HEAD:refs/heads/verified'],check=True,capture_output=True);assert git(bare,'rev-parse','verified').decode().strip()==commit
 assert(root/'controls/.gitattributes').read_bytes()==b'* -text\n'
 for name in git(bare,'ls-tree','-r','--name-only','verified').decode().splitlines():assert(root/'controls'/name).read_bytes()==git(bare,'show','verified:'+name)
def loaded_bytes(root,record,folder):
 rows=load(root/record);assert rows
 for row in rows:
  b=(root/folder/row['sha256']).read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(row['size'],row['sha256'])
 return len(rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));nas=Path(q['archive']);assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);restored={};catalogs={}
 for name,ref in q['catalogs'].items():
  b=(nas/ref['relative_path']).read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(ref['bytes'],ref['sha256']);cat=json.loads(b);assert cat['members']==ref['members'];package=out/(name+'-package');package.mkdir()
  for part in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(cat['objects'][part],nas),package/part)
  proof=restore_native_bundle(package/'bundle.json',out/name,compatibility=ALIAS_ADAPTER);assert proof['archive_members_verified']==ref['members'];write(out/(name+'-restoration.json'),proof);r=out/name;assert load(r/'analysis.json')==cat['analysis'];assert load(r/'source-before.json')==load(r/'source-after.json');control(r,cat['controls_commit']);loaded_bytes(r,'reader-loaded-files.json','reader-loaded-bytes');restored[name]=r;catalogs[name]=cat;write(out/'progress.json',dict(restored=list(restored),members=sum(catalogs[n]['members']for n in restored)))
 peer=load(restored['reader']/'analysis.json');gallery=load(restored['gallery']/'analysis.json');assert peer['source_primary']==gallery['source_primary'];assert peer['rows']==gallery['rows']and peer['controls_Git_verified']==gallery['controls_Git_verified'];assert peer['actual_native_loaded_sets_verified']==gallery['actual_native_loaded_sets_verified'];assert peer['source_model_revision']==gallery['source_model_revision']and peer['fixed_threshold']==gallery['fixed_threshold'];events=load(restored['reader']/'actual-events.json');assert len(events)==128 and events==load(restored['gallery']/'actual-events.json');assert len({e['trial_id']for e in events})==128
 expected=set()
 for row in peer['rows']:
  case=row['case'];a=load(restored['reader']/(case+'-audit.json'));b=load(restored['gallery']/'prepared/audits'/(case+'.json'));assert a['frozen_model_verified']and b['frozen_model_verified'];assert a['metrics']['pooled_counts']==row['counts']==b['metrics']['pooled_counts']
  for i in range(8):
   for suffix in ['.png','.svg','-positive-full.png','-positive-full.svg']:expected.add(case+'-'+str(i)+suffix)
 actual={p.relative_to(restored['gallery']/'report').as_posix()for p in(restored['gallery']/'report').rglob('*')if p.is_file()and p.suffix in('.png','.svg')};assert actual==expected and len(expected)==512
 native=load(restored['native9']/'analysis.json');gate=native['gate_result'];assert gate['validity']=='valid'and gate['assertion_status']=='failed'and gate['inventory']['observed']==9;assert gate['inventory']['failed_test_ids']==['NativeImageRestSnapshot.RepeatedArchiveAndPoolReuseAt20000'];loaded_bytes(restored['native9'],'native-gate/process/loaded-files.json','actual-native-loaded-bytes');junits=[]
 for path in(restored['native9']/'native-gate').rglob('*.xml'):
  try:xml=ET.parse(path).getroot()
  except ET.ParseError:continue
  if xml.tag in('testsuite','testsuites')and list(xml.iter('testcase')):junits.append((path,xml))
 assert len(junits)==1;cases=list(junits[0][1].iter('testcase'));assert len(cases)==9;ids=[z.attrib['classname']+'.'+z.attrib['name']for z in cases];assert sorted(ids)==sorted(native['expected_test_ids']);failed=[z.attrib['classname']+'.'+z.attrib['name']for z in cases if list(z.iter('failure'))];assert failed==gate['inventory']['failed_test_ids'];assert not any(list(z.iter('skipped'))or list(z.iter('error'))for z in cases)
 result=dict(kind='independent_allpositions128_gallery_and_native9_evidence_acceptance',schema_version=1,accepted_source_catalogs=q['catalogs'],all_member_counts=dict(reader=46,gallery=718,native9=110),all_members_verified=874,observations=128,case_audits_cross_checked=16,expected_PNG=256,expected_SVG=256,actual_events_exactly_equal=True,own_controls_and_loaded_library_bytes_verified=True,native9=dict(observed=9,passed=8,failed=failed,JUnit_independently_parsed=True,failed_assertions_not_promoted=True),primary975_was_independently_read_by_peer_not_recalculated_here=True,visual_review_complete=False,new_Train=False,new_native_calculation=False,whole_stage_accepted=False,scientific_verdict=None);write(out/'analysis.json',result);assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);loaded=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'acceptor-loaded-files.json',loaded);folder=out/'acceptor-loaded-bytes';folder.mkdir()
 for row in loaded:
  assert file_record(Path(row['path']))==row;p=folder/row['sha256']
  if not p.exists():shutil.copyfile(row['path'],p)
  b=p.read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(row['size'],row['sha256'])
 files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and p.name!='worker.log'and not any(part in restored or part.endswith(('-package','.git'))for part in p.relative_to(out).parts)}
 for name in ['.gitattributes','worker.py','request.json']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle;packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);catalog=dict(kind=result['kind']+'_evidence',schema_version=1,analysis=result,members=len(packed['members']),objects={name:store(out/'evidence'/name,nas)for name in ['bundle.json','primary.tar.xz']},controls_commit=git(c,'rev-parse','HEAD').decode().strip());p=nas/'experiments/2026-11-28/Classic-allpositions128-and-native9-independent-accepted-fr759.json';assert not p.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();p.write_bytes(raw);assert p.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),members=874,native9_failed_assertion_retained=True,visual_review_complete=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
