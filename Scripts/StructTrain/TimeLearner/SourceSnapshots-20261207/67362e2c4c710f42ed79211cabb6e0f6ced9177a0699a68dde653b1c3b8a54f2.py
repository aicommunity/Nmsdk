from pathlib import Path
import sys,json,os,hashlib,tarfile,stat,datetime,subprocess
control=Path(__file__).parent;spec=json.loads((control/'specification.json').read_bytes());source=Path(spec['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.runtime import file_record
output=Path(spec['output']);owner=inspect(output/'process/contained');binding=owner['binding'];ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]
assert binding['initial_main_pid']==os.getpid() and binding['initial_start_ticks']==ticks and Path('/proc/self/cgroup').read_text().strip()=='0::'+binding['control_group']
assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD']).decode().strip()==spec['tool_commit'];assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=no'])
registry=Reservations.open_existing(Path(spec['base'])/'resource-reservations.sqlite3');lease=registry.reserve(spec['job_id'],[dict(path=p,access='read')for p in [*spec['roots'].values(),str(control),str(source)]]+[dict(path=str(output),access='write')],ttl_seconds=5400,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=4*1024**3))
(output/'reservation.json').write_text(json.dumps(lease,indent=2)+'\n');os.nice(10)
def guard():
 for unit in spec['closed_units']:
  current=inspect(unit['directory']);assert current['all_processes_closed'] and current['binding']==unit['binding']
 for role,dirname in spec['roots'].items():
  root=Path(dirname);found={}
  for folder,dirs,leaves in os.walk(root,followlinks=False):
   assert all(not(Path(folder)/d).is_symlink()for d in dirs);dirs[:]=[d for d in dirs if d not in ('.git','__pycache__')]
   for leaf in leaves:
    p=Path(folder)/leaf;s=p.lstat();found[p.relative_to(root).as_posix()]=dict(bytes=s.st_size,mtime_ns=s.st_mtime_ns,inode=s.st_ino,link=os.readlink(p)if p.is_symlink()else None)
  assert found==spec['namespace'][role],('source_namespace_changed',role)
guard();sources={};aliases=[]
for role,dirname in spec['roots'].items():
 root=Path(dirname)
 for relative,entry in spec['namespace'][role].items():
  p=root/relative;logical=role+'/'+relative
  if entry['link'] is not None:
   assert p.name in ALIASES;target=Path(entry['link']);level=p.name.removeprefix('NeuroModeler.')
   assert target.name==entry['link'] and target.name.startswith('NeuroModeler.')and '.log.'+level+'.'in target.name
   assert p.resolve(strict=True)==p.parent/target and (p.parent/target).is_file()and not(p.parent/target).is_symlink()
   aliases.append(dict(logical_name=logical,link_text=entry['link'],retained_as_regular_bytes=True));p=p.parent/target
  assert stat.S_ISREG(p.stat().st_mode) and p.stat().st_size<=spec['maximum_member_bytes'];sources[logical]=p
assert len(sources)<10000 and sum(p.stat().st_size for p in sources.values())<=spec['maximum_total_bytes']
bundle=create_native_bundle(sources,output/'packed',dictionary_bytes=32*1024**2,deduplicate_content=True);assert bundle['archive_bytes']<=spec['maximum_archive_bytes']
seen={};regular=0;references=0
with tarfile.open(output/'packed/primary.tar.xz',mode='r|xz')as stream:
 for member in stream:
  assert member.name in bundle['members']and member.name not in seen;expected=bundle['members'][member.name]
  if member.isfile():
   assert member.size==expected['bytes']
   with stream.extractfile(member)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected['sha256']
   regular+=1
  else:
   assert member.islnk()and member.size==0 and member.linkname in seen and seen[member.linkname]==expected;references+=1
  seen[member.name]=expected
assert seen==bundle['members'];guard()
result=dict(kind='timelearner_closed_science_primary_bytes',schema_version=1,job_id=spec['job_id'],members=len(seen),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],archive=file_record(output/'packed/primary.tar.xz'),bundle=file_record(output/'packed/bundle.json'),all_members_verified=True,regular_members=regular,content_references=references,verified_glog_aliases=aliases,closed_source_units=len(spec['closed_units']),source_files_unchanged=True,independent_host_restore=False,source_Train_outcome='budget_exhausted',native_scientific_verdict_not_inferred_from_archive=True,scientific_verdict=None)
(output/'collection-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
