
from pathlib import Path,PurePosixPath,PureWindowsPath
import os,sys,json,hashlib,gzip,time,stat,traceback,threading,shutil
A=Path(CFG['actor']);B=Path(CFG['base']);O=Path(CFG['output']);AR=Path(CFG['archive']);sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.external_archive import _native_path
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
EXT={'.py','.ps1','.psm1','.sh','.bash','.cmd','.bat','.js','.mjs','.r','.rb','.pl','.lua','.vbs','.ipynb','.tex'}
VENDOR={'site-packages','dist-packages','node_modules','.venv','venv','vcpkg','buildtrees','downloads','__pycache__','.git'}
lease=None;stop=threading.Event();reg=None;t=None
if os.name!='nt':
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 reg=Reservations.open_existing(B/'resource-reservations.sqlite3');resources=[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read'),dict(path='/home/user',access='read'),dict(path=str(B),access='read')]
 if CFG['host']=='4':resources.append(dict(path='/mnt/disk2tb/Nmsdk-StructTrainExpData',access='read'))
 lease=reg.reserve(CFG['job'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=1024**3))
 def beat():
  while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
 t=threading.Thread(target=beat,daemon=True);t.start()
try:
 O.mkdir(parents=True,exist_ok=True);bank=O/'sources';bank.mkdir(exist_ok=False);seen=set();rows=[];cases=0;missing=0;excluded=0;errors=[];bytes_stored=0
 def eligible(name):
  p=PurePosixPath(name.replace('\\','/'));return p.suffix.lower()in EXT and not any(s.lower()in VENDOR for s in p.parts)
 def capture(path,provenance,expected=None):
  global missing,excluded,bytes_stored
  p=_native_path(Path(path),long_descendants=True);key=str(p)
  if key in seen:return
  seen.add(key)
  if any(s in str(p).lower()for s in('nmsdk-axone','/axone/','\\axone\\')):excluded+=1;return
  if not p.exists():missing+=1;return
  if not p.is_file():excluded+=1;return
  pre=p.stat();assert pre.st_size<=32*1024**2,'script_over_size_budget:'+str(p)
  raw=p.read_bytes();post=p.stat();assert(pre.st_size,pre.st_mtime_ns,pre.st_ino)==(post.st_size,post.st_mtime_ns,post.st_ino),'script_changed_during_read'
  sha=hashlib.sha256(raw).hexdigest();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();dest=bank/(sha+p.suffix.lower())
  if not dest.exists():dest.write_bytes(raw);bytes_stored+=len(raw)
  assert bytes_stored<768*1024**2,'unique_source_budget'
  rows.append(dict(original=str(Path(path)),sha256=sha,git_blob_sha1=blob,bytes=len(raw),bank_file=dest.name,provenance=provenance,expected_archive_record=expected,changed_since_archive=(expected is not None and (expected['sha256']!=sha or expected['bytes']!=len(raw)))))
 cat=AR/'maintenance/2026-12-06'/('host-'+CFG['host']+'-closed-result-pack-'+('a2'if CFG['host']=='14'else'a1')+'.json');data=json.loads(cat.read_bytes())
 for c in data['cases']:
  idx=json.loads(ar.resolve(c['package_files']['bundle/bundle.json'],AR).read_bytes());roots=c['original_source_roots'];cases+=1
  for name,expected in idx['members'].items():
   if not eligible(name):continue
   label,rel=name.split('/',1);root=Path(roots[label]);capture(root/Path(PurePosixPath(rel)),dict(kind='archived_case',case=c['case'],catalogue=str(cat)),expected)
  if cases%100==0:print(json.dumps(dict(host=CFG['host'],cases=cases,code_locations=len(rows),unique_source_bytes=bytes_stored)),flush=True)
 support=AR/'maintenance/2026-12-07/support-file-sets-a1.json'
 for e in json.loads(support.read_bytes())['entries']:
  if e['source_host']!=CFG['host']:continue
  mapping=json.loads(ar.resolve(e['package_files']['original-paths.json'],AR).read_bytes());idx=json.loads(ar.resolve(e['package_files']['bundle/bundle.json'],AR).read_bytes())
  for name,r in mapping['selected'].items():
   if eligible(r['original']):capture(r['original'],dict(kind='support_file_set',catalogue=str(support),member=name),idx['members'][name])
 for p in B.iterdir():
  if p.is_file()and eligible(str(p)):capture(str(p),dict(kind='current_base_loose_source'))
 with gzip.open(O/'script-locations.jsonl.gz','wt',encoding='utf-8',newline='\n')as f:
  for r in rows:f.write(json.dumps(r,ensure_ascii=False)+'\n')
 write_json_record(O/'result.json',dict(kind='TimeLearner_postmigration_source_code_audit',schema_version=1,host=CFG['host'],archive_cases=cases,code_locations=len(rows),unique_source_files=len(list(bank.iterdir())),unique_source_bytes=bytes_stored,missing_original_code_locations=missing,excluded=excluded,changed_code_locations=sum(r['changed_since_archive']for r in rows),original_files_changed=False,original_files_deleted=0),output_root=O)
 print(json.dumps(dict(completed=True,locations=len(rows),unique_files=len(list(bank.iterdir())),source_bytes=bytes_stored)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:
 stop.set()
 if t:t.join(15)
 if lease:reg.release(lease['token'],note='Read-only script source capture before verified dataset retirement')
