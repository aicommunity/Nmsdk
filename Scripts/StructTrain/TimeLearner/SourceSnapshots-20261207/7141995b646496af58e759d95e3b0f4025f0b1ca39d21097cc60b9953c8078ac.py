from pathlib import Path
import sys,os,json,hashlib,tarfile,gzip,subprocess
b=Path('/home/user/timelearner-refactor');s=b/'source-recorded-terminal-source-a1';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.contained_process import inspect
name='s11-recorded-terminal-source3-elder-a1';job=b/'readbacks'/name;control=b/'requests/recorded-terminal-source3-a1'
closure=inspect(job/'process/contained');assert closure['all_processes_closed']
result=json.loads((job/'worker/validation/result.json').read_bytes());terminal=json.loads((job/'worker/terminal.json').read_bytes());assert terminal['operation_passed'] and result['executed_tests']==3 and result['assertion_status']=='passed' and not result['errors'] and not result['failures'] and not result['skipped']
origin=json.loads(next(control.glob('Docs/StructTrain/TimeLearner/ValidationPlans/*/fixture-origin.json')).read_bytes());ar=Path('/mnt/nmsdk-structtrain-archive')
with tarfile.open(resolve(origin['parent_archive'],ar),'r:gz') as tar:parent=json.load(tar.extractfile('manifest.json'))
fixture=b/'publications/recorded-terminal-source3-fixture-a1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024**2),b''):h.update(block)
 return h.hexdigest()
for relative,row in origin['files'].items():
 expected=parent['files'][row['member']];assert all(expected[k]==row[k] for k in ('bytes','sha256'))
 p=fixture/relative;assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
staging=b/'operations/recorded-terminal-source3-primary-a1';assert not staging.exists();staging.mkdir(parents=True)
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(staging/'collector.py').write_bytes(raw)
def git(*args):return subprocess.check_output(['git','-c','gc.auto=0','-C',str(control),*args],stderr=subprocess.PIPE,timeout=120)
bundle=staging/'controls.bundle';git('bundle','create',str(bundle),'--all')
files=[('collection/collector.py',staging/'collector.py'),('controls.bundle',bundle)]
for role,folder in [('job',job),('controls',control)]:
 paths=[folder/os.fsdecode(x) for x in git('ls-files','-z').split(b'\0') if x] if role=='controls' else [p for p in folder.rglob('*') if p.is_file()]
 for p in paths:assert not p.is_symlink();files.append((role+'/'+p.relative_to(folder).as_posix(),p))
records={key:dict(bytes=p.stat().st_size,sha256=sha(p),mtime_ns=p.stat().st_mtime_ns) for key,p in files};assert len(files)==len(records) and sum(x['bytes'] for x in records.values())<64*1024**2
manifest=dict(kind='timelearner_recorded_terminal_source3_primary',schema_version=1,Python_root='1cac1b0e04dc0a7ce009813b9814c340ade1edd4',native_root='893b7344eb8794e5ef981eb133e669b6060e5aa3',controls=git('rev-parse','HEAD').decode().strip(),result=result,closure=closure,files=records,
 fixture_recipe=dict(parent_archive=origin['parent_archive'],members=origin['files'],member_bytes_independently_verified=True),scope='Three production source-reader checks on real restored Classic/Branch states; no new native Train/Test or classification claim.',scientific_verdict=None)
(staging/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');archive=staging/'primary.tar.gz'
with archive.open('xb') as output:
 with gzip.GzipFile(fileobj=output,mode='wb',mtime=0,compresslevel=6) as zipped:
  with tarfile.open(fileobj=zipped,mode='w|') as tar:
   for key,p in [('manifest.json',staging/'manifest.json'),*files]:
    info=tarfile.TarInfo(key);info.size=p.stat().st_size;info.mode=0o644
    with p.open('rb') as f:tar.addfile(info,f)
for key,p in files:assert sha(p)==records[key]['sha256'] and p.stat().st_mtime_ns==records[key]['mtime_ns']
with tarfile.open(archive,'r:gz') as tar:
 members=tar.getmembers();assert len(members)==len(records)+1 and all(m.isfile() for m in members)
 for m in members:
  if m.name=='manifest.json':assert json.load(tar.extractfile(m))==manifest;continue
  raw=tar.extractfile(m).read();assert len(raw)==records[m.name]['bytes'] and hashlib.sha256(raw).hexdigest()==records[m.name]['sha256']
ref=store(archive,ar);assert sha(resolve(ref,ar))==sha(archive)
record=dict(kind=manifest['kind'],schema_version=1,primary=ref,members_verified=len(records)+1,parent_primary=origin['parent_archive'],parent_fixture_files_verified=len(origin['files']),Python_root=manifest['Python_root'],controls=manifest['controls'],tests=3,passed=True,whole_group_closed=True,scientific_verdict=None)
catalog=ar/'experiments/2026-11-19/native-terminal-portable/recorded-source3-elder-a1.json';assert not catalog.exists();catalog.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(dict(catalog=str(catalog).replace(str(ar)+'/',''),record=record)))
