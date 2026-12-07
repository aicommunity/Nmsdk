from pathlib import Path
import subprocess,os,json,ast,shlex
T=Path(os.environ['TEMP']);D=Path('E:/Science-Repo/TimeLearner-Documents');info=json.loads((T/'tl-document-support-archive-local-20261206.json').read_bytes());P=Path(info['path']);assert P.is_file()
S=r'''
from pathlib import Path,PurePosixPath
import sys,os,json,hashlib,threading,tarfile,shutil,datetime,resource
resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
I=INFO;B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/matched-physical-485c2ee51047-20261204';AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');O=B/'readbacks/document-support-local-consolidation-20261206-a1'
assert B.resolve(strict=True)==B and AR.resolve(strict=True)==AR and not O.exists();O.mkdir()
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
registry=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=registry.reserve('M40-document-support-local-consolidation-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=3600,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=2*I['bytes']+64*1024**2))
stop=threading.Event();errors=[]
def beat():
 while not stop.wait(10):
  try:registry.heartbeat(lease['token'],ttl_seconds=3600)
  except Exception as e:errors.append(repr(e));return
t=threading.Thread(target=beat,daemon=True);t.start()
P=O/'received-support.tar.xz'
try:
 assert shutil.disk_usage(B).free>=8*1024**3+2*I['bytes']+64*1024**2
 h=hashlib.sha256();count=0
 with P.open('xb')as f:
  for chunk in iter(lambda:sys.stdin.buffer.read(1024**2),b''):
   count+=len(chunk);assert count<=I['bytes'];f.write(chunk);h.update(chunk)
  f.flush();os.fsync(f.fileno())
 assert count==I['bytes']and h.hexdigest()==I['sha256']
 ref=store(P,AR);assert ref['sha256']==I['sha256']and ref['bytes']==I['bytes'];object_path=resolve(ref,AR)
 with tarfile.open(object_path,'r:xz')as tar:
  first=tar.next();assert first.name=='support-inventory.json'and first.isfile()
  raw=tar.extractfile(first).read();inv=json.loads(raw);assert inv['kind']=='TimeLearner_document_support_inventory'
  members=inv['members'];assert len(members)==I['member_files'];seen=set();regular={};hardlinks=0
  for member in tar:
   if member.name=='support-inventory.json':continue
   assert(member.isfile()or member.islnk())and member.name.startswith('files/')
   name=member.name[len('files/'):];q=PurePosixPath(name)
   assert not q.is_absolute()and'..'not in q.parts and name in members and name not in seen;seen.add(name)
   e=members[name]
   if member.islnk():
    assert member.size==0 and member.linkname in regular and regular[member.linkname]==e;hardlinks+=1
   else:
    assert member.size==e['bytes'];h=hashlib.sha256();n=0
    with tar.extractfile(member)as f:
     for chunk in iter(lambda:f.read(1024**2),b''):h.update(chunk);n+=len(chunk)
    assert n==e['bytes']and h.hexdigest()==e['sha256'];regular[member.name]=e
  assert seen==set(members)
 with(O/'support-inventory.json').open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
 inventory_ref=store(O/'support-inventory.json',AR)
 assert not errors,errors
 receipt=dict(kind='TimeLearner_document_support_external_archive_verified',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),archive_reference=ref,inventory_reference=inventory_ref,all_archive_members_verified=True,member_files=len(members),backward_hardlink_references_verified=hardlinks,source_logical_bytes=sum(r['bytes']for r in members.values()),source_root=inv['source_root'],new_working_root='E:/OneDrive/Science/AI/AIMI/Doktorat-TimeLearner',source_documents_not_targets=True,archive_path=str(object_path),new_native_calls=0)
 record=write_json_record(O/'receipt.json',receipt,output_root=O)
 catalog=AR/'maintenance/2026-12-06/document-support-local-consolidation-a1.json';catalog.parent.mkdir(parents=True,exist_ok=True)
 write_json_record(catalog,receipt,output_root=catalog.parent)
 receipt['catalogue_path']=str(catalog)
 resolve(ref,AR);final_hash=hashlib.sha256()
 with P.open('rb')as f:
  for chunk in iter(lambda:f.read(1024**2),b''):final_hash.update(chunk)
 assert final_hash.hexdigest()==ref['sha256'];P.unlink()
finally:stop.set();t.join(15);registry.release(lease['token'],note='Historical document support archived and every tar member verified; source retirement is a separate local operation')
print(json.dumps(receipt))
'''
s=S.replace('INFO',repr(info));ast.parse(s)
cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -c '+shlex.quote(s)]
with P.open('rb')as f:p=subprocess.run(cmd,stdin=f,capture_output=True,encoding='utf8',text=True,timeout=3600)
(T/'tl-document-support-archive-remote-transport-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
assert p.returncode==0,p.stderr[-2000:]
x=json.loads(p.stdout);assert x['all_archive_members_verified']and x['archive_reference']['sha256']==info['sha256']and x['member_files']==info['member_files']
O=D/'_Maintenance/2026-12-06-storage-cleanup'
(O/'document-support-external-verification.json').write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8')
(O/'document-support.tar.xz.archive.json').write_text(json.dumps(x['archive_reference'],ensure_ascii=False,indent=2),'utf8')
print(json.dumps(x),flush=True)
