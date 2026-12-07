from pathlib import Path
import subprocess,os,json,ast,concurrent.futures,sys
T=Path(os.environ['TEMP'])
S=r'''
from pathlib import Path
import os,sys,json,hashlib,collections,struct,shutil,datetime
B=Path(BASE);A=Path(ACTOR);O=B/OUT_NAME;assert B.resolve(strict=True)==B and not O.exists();O.mkdir()
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
protected=[p for p in B.iterdir()if p.is_dir()and'h1-inhibition'in p.name.lower()]

def record(p,full=True):
 assert p.is_relative_to(B)and p.resolve(strict=True)==p and all(not q.is_symlink()and not q.is_junction()for q in(p,*p.parents))
 with p.open('rb')as f:
  a=os.fstat(f.fileno());header=f.read(32);h=hashlib.sha256()
  if full:
   f.seek(0)
   for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  z=os.fstat(f.fileno())
 ident=lambda x:[x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink]
 assert ident(a)==ident(z)and p.stat().st_ino==a.st_ino
 return dict(path=str(p),identity=ident(a),sha256=h.hexdigest()if full else None,header_hex=header.hex())
groups=collections.defaultdict(list);unsupported=[];library_count=0
for runtime in RUNTIMES:
 root=Path(runtime['path']);assert root.parent==B and root.name.startswith('runtime-')and'axone'not in root.name.lower()
 for item in runtime['caches']:
  p=Path(item['path']);r=record(p)
  good=bytes.fromhex(r['header_hex']).startswith(b'!<arch>\n')if p.suffix.lower()in('.a','.lib')else bytes.fromhex(r['header_hex']).startswith(b'Microsoft C/C++ MSF')
  if not good or r['identity'][4]!=1:unsupported.append(str(p));continue
  library_count+=1;groups[(r['sha256'],r['identity'][1])].append(r)
rows=[]
for g in groups.values():
 keeper=min(g,key=lambda r:(not any(Path(r['path']).is_relative_to(p)for p in protected),r['path']))
 for r in g:
  if r!=keeper and not any(Path(r['path']).is_relative_to(p)for p in protected):rows.append(dict(target=r,keeper=keeper))
objects=[];builds=[];skipped=[]
for name in BUILDS:
 p=B/name;cache=p/'CMakeCache.txt'
 if p in protected or not cache.is_file():continue
 text=cache.read_text('utf8',errors='replace');home=next((x.split('=',1)[1]for x in text.splitlines()if x.startswith('CMAKE_HOME_DIRECTORY:INTERNAL=')),None)
 if not home:continue
 source=Path(home)
 if not source.is_relative_to(B)or not(source/'CMakeLists.txt').is_file()or any(x in str(source).lower()for x in('axone','arbor')):skipped.append(dict(build=str(p),reason='source_not_a_retained_private_TimeLearner_tree'));continue
 cr=record(cache);count=0
 for base,ds,fs in os.walk(p,followlinks=False):
  ds[:]=[d for d in ds if not(Path(base)/d).is_symlink()and not(Path(base)/d).is_junction()]
  if'CMakeFiles'not in Path(base).parts:continue
  for n in fs:
   if not n.lower().endswith('.obj'):continue
   f=Path(base)/n;r=record(f,False);head=bytes.fromhex(r['header_hex']);machine=int.from_bytes(head[:2],'little')
   good=machine in(0x8664,0x14c,0xaa64)or(head[:4]==b'\0\0\xff\xff'and int.from_bytes(head[6:8],'little')in(0x8664,0x14c,0xaa64))
   if not good or r['identity'][4]!=1:continue
   objects.append(dict(target=r,build=str(p),source=str(source),cmake_cache=cr,reason='regenerable_CMake_COFF_object_in_retired_build'));count+=1
 builds.append(dict(build=str(p),source=str(source),objects=count))
plan=dict(kind='TimeLearner_Windows_retired_build_cache_plan',schema_version=1,root=str(B),protected_runtimes_and_builds=[str(p)for p in protected],libraries_scanned=library_count,duplicate_libraries=rows,derived_objects=objects,builds=builds,unsupported_libraries_retained=unsupported,skipped_builds=skipped,source_trees_and_installed_dependencies_untouched=True,executables_shared_libraries_and_primary_data_never_targets=True,protected_Axone=True)
if len(json.dumps(plan,ensure_ascii=False,indent=2).encode('utf8'))>12*1024**2:
 parts=[]
 for start in range(0,len(objects),1000):
  part=write_json_record(O/('objects-%05d.json'%(start//1000)),dict(kind='TimeLearner_derived_object_plan_part',rows=objects[start:start+1000]),output_root=O)
  parts.append(part['file'])
 plan['derived_object_parts']=parts;plan['derived_objects']=[]
r=write_json_record(O/'plan.json',plan,output_root=O)
result=dict(kind='TimeLearner_Windows_reviewable_build_cache_plan',path=str(O/'plan.json'),plan_sha256=r['file']['sha256'],duplicate_libraries=len(rows),duplicate_library_bytes=sum(r['target']['identity'][1]for r in rows),derived_objects=len(objects),derived_object_bytes=sum(r['target']['identity'][1]for r in objects),protected_runtimes_and_builds=plan['protected_runtimes_and_builds'],sample_duplicate_libraries=[dict(target=r['target']['path'],keeper=r['keeper']['path'])for r in rows[:3]],builds_with_objects=len([r for r in builds if r['objects']]),skipped_builds=len(skipped),free_bytes=shutil.disk_usage(B).free)
write_json_record(O/'result.json',result,output_root=O);print(json.dumps(result))
'''
configs=[('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe'),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]
def one(c):
 h,b,py=c;v=json.loads(json.loads((T/('tl-cleanup-Windows-'+h+'-data-cache-inventory-20261206.json')).read_bytes())['stdout']);a=v['actors'][-1];builds=[r['path']for r in v['sizes']if r['path'].startswith(('build-','bt-'))and'/'not in r['path']]
 s=S.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('OUT_NAME',repr('readbacks/storage-cleanup-build-caches-20261206-a2'if h=='14'else'readbacks/storage-cleanup-build-caches-20261206-a1')).replace('RUNTIMES',repr(v['runtimes'])).replace('BUILDS',repr(builds));ast.parse(s)
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.'+h,'"'+py+'" -X utf8 -B -'],input=s,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=1500)
 (T/('tl-cleanup-Windows-'+h+'-build-cache-plan-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 return dict(host=h,returncode=p.returncode,stdout=p.stdout[-3500:],stderr=p.stderr[-1500:])
selected=set(sys.argv[1:])or{'8','14'}
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for x in pool.map(one,[c for c in configs if c[0]in selected]):print(json.dumps(x),flush=True)
