from pathlib import Path
import subprocess,os,json,ast,concurrent.futures,sys
T=Path(os.environ['TEMP'])
S=r'''
from pathlib import Path
import os,sys,json,hashlib,subprocess,base64,shutil,datetime
B=Path(BASE);A=Path(ACTOR);O=B/OUT_NAME;P=O/'plan.json'
assert B.resolve(strict=True)==B and hashlib.sha256(P.read_bytes()).hexdigest()==PLAN_SHA
plan=json.loads(P.read_bytes());assert plan['root']==str(B)and plan['kind']=='TimeLearner_Windows_retired_build_cache_plan'
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record

def guard():
 code=r"$ErrorActionPreference='Stop'; $p=@(Get-CimInstance Win32_Process | Where-Object { ($_.Name -match '^(NeuroModeler.*|cmake|ninja|cl|link|MSBuild)\.exe$') -or (($_.Name -match '^python(w)?\.exe$') -and ($_.CommandLine -match 'TimeLearnerWorker')) } | Select-Object ProcessId,Name); $t=@(Get-ScheduledTask | Where-Object { $_.TaskName -match 'TimeLearner|Nmsdk|Axone' -and [string]$_.State -eq 'Running' } | Select-Object TaskName); @{processes=$p;tasks=$t} | ConvertTo-Json -Compress"
 c=base64.b64encode(code.encode('utf-16le')).decode()
 p=subprocess.run(['powershell','-NoProfile','-NonInteractive','-EncodedCommand',c],capture_output=True,encoding='utf8',errors='replace',timeout=90,creationflags=subprocess.CREATE_NO_WINDOW)
 assert p.returncode==0,p.stderr[-1000:];x=json.loads(p.stdout);assert not x['processes']and not x['tasks'],x
 return x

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

guard_before=guard();rows=plan['duplicate_libraries'];protected=[Path(p)for p in plan['protected_runtimes_and_builds']]
all_objects=list(plan['derived_objects'])
for part in plan.get('derived_object_parts',[]):
 p=Path(part['path']);assert p.parent==O and p.resolve(strict=True)==p;raw=p.read_bytes();assert len(raw)==part['size']and hashlib.sha256(raw).hexdigest()==part['sha256']
 x=json.loads(raw);assert x['kind']=='TimeLearner_derived_object_plan_part';all_objects.extend(x['rows'])
selected_indexes=[i for i,r in enumerate(all_objects)if not any(n in r['target']['path'].lower()for n in('axone','arbor'))and not any(Path(r['target']['path']).is_relative_to(p)for p in protected)]
objects=[all_objects[i]for i in selected_indexes]
protected_object_files_retained=len(all_objects)-len(objects)
targets={r['target']['path']for r in rows}|{r['target']['path']for r in objects};assert len(targets)==len(rows)+len(objects)
for r in rows:
 t,k=r['target'],r['keeper'];p=Path(t['path']);q=Path(k['path'])
 assert p.parent.name=='Lib.CMake'and p.parent.parent.name.startswith('runtime-')and p.suffix.lower()in('.a','.lib','.pdb')and p.parent.parent.parent==B
 assert k['path']not in targets and t['sha256']==k['sha256']and t['identity'][1]==k['identity'][1]
 assert not any(p.is_relative_to(z)for z in protected)and'axone'not in str(p).lower()
 assert record(p)==t and record(q)==k
checked=set()
for r in objects:
 p=Path(r['target']['path']);build=Path(r['build']);source=Path(r['source']);cache=Path(r['cmake_cache']['path'])
 assert build.parent==B and build.name.startswith(('build-','bt-'))and p.is_relative_to(build)and'CMakeFiles'in p.parts and p.suffix.lower()=='.obj'
 assert not any(p.is_relative_to(z)for z in protected)and'axone'not in str(p).lower()
 assert source.resolve(strict=True)==source and source.is_relative_to(B)and(source/'CMakeLists.txt').is_file()
 if str(cache)not in checked:assert record(cache)==r['cmake_cache'];checked.add(str(cache))
 assert record(p,False)==r['target']and r['target']['identity'][4]==1
before=shutil.disk_usage(B).free;removed_lib=0;removed_obj=0;freed_lib=0;freed_obj=0;skips=[]
write_json_record(O/'selected-apply-plan.json',dict(kind='reviewed_retired_Windows_build_cache_selection',source_plan_sha256=PLAN_SHA,duplicate_libraries=rows,selected_derived_object_indexes=selected_indexes,protected_object_files_retained=protected_object_files_retained),output_root=O)
with(O/'apply-journal.jsonl').open('x',encoding='utf8')as j:
 def emit(x):j.write(json.dumps(x,ensure_ascii=False)+'\n');j.flush();os.fsync(j.fileno())
 emit(dict(event='all_preimages_validated',plan_sha256=PLAN_SHA,guard=guard_before,scientific_data_targets=0))
 for r in rows:
  t,k=r['target'],r['keeper'];p=Path(t['path']);q=Path(k['path']);assert record(p)==t and record(q)==k
  emit(dict(event='unlink_duplicate_library_intent',target=t,keeper=k))
  try:p.unlink()
  except PermissionError as e:skips.append(dict(path=str(p),reason=repr(e)));emit(dict(event='retained_locked_file',path=str(p)));continue
  removed_lib+=1;freed_lib+=t['identity'][1];emit(dict(event='unlinked_duplicate_library',path=str(p),bytes=t['identity'][1]))
 guard_middle=guard()
 for start in range(0,len(objects),64):
  batch=objects[start:start+64]
  for r in batch:assert record(Path(r['target']['path']),False)==r['target']
  emit(dict(event='unlink_regenerable_object_batch_intent',rows=batch))
  completed=[]
  for r in batch:
   p=Path(r['target']['path'])
   try:p.unlink()
   except PermissionError as e:skips.append(dict(path=str(p),reason=repr(e)));continue
   removed_obj+=1;freed_obj+=r['target']['identity'][1];completed.append(str(p))
  emit(dict(event='unlinked_regenerable_objects',paths=completed))
 for k in {r['keeper']['path']:r['keeper']for r in rows}.values():assert record(Path(k['path']))==k
 result=dict(kind='TimeLearner_Windows_retired_build_cache_cleanup',host=HOST,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),plan_sha256=PLAN_SHA,duplicate_libraries_removed=removed_lib,duplicate_library_bytes=freed_lib,derived_objects_removed=removed_obj,derived_object_bytes=freed_obj,protected_object_files_retained=protected_object_files_retained,free_bytes_before=before,free_bytes_after=shutil.disk_usage(B).free,locked_files_retained=skips,all_retained_library_copies_verified=True,primary_data_untouched=True,source_trees_and_dependencies_untouched=True,protected_H1_baselines=plan['protected_runtimes_and_builds'],Axone_untouched=True)
 emit(dict(event='complete',**result))
write_json_record(O/'apply-result.json',result,output_root=O);print(json.dumps(result))
'''
configs=[('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe'),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]
def one(c):
 h,b,py=c;v=json.loads(json.loads((T/('tl-cleanup-Windows-'+h+'-data-cache-inventory-20261206.json')).read_bytes())['stdout']);a=v['actors'][-1];review=json.loads(json.loads((T/('tl-cleanup-Windows-'+h+'-build-cache-plan-20261206.json')).read_bytes())['stdout'])
 s=S.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('OUT_NAME',repr('readbacks/storage-cleanup-build-caches-20261206-a2'if h=='14'else'readbacks/storage-cleanup-build-caches-20261206-a1')).replace('PLAN_SHA',repr(review['plan_sha256'])).replace('HOST',repr(h));ast.parse(s)
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.'+h,'"'+py+'" -X utf8 -B -'],input=s,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=2400)
 (T/('tl-cleanup-Windows-'+h+'-build-cache-deletion-result-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 return dict(host=h,returncode=p.returncode,stdout=p.stdout[-3500:],stderr=p.stderr[-1500:])
selected=set(sys.argv[1:]);assert selected and selected<={'8','14'}
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for x in pool.map(one,[c for c in configs if c[0]in selected]):print(json.dumps(x),flush=True)
