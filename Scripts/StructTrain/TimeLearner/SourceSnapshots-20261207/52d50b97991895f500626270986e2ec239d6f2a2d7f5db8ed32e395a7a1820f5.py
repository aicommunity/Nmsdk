from pathlib import Path,PurePosixPath
import datetime,hashlib,json,os,re,subprocess,sys,traceback
sys.dont_write_bytecode=True
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-cyclic-selection-sdk237-win-fc13';controls=b/'controls/cyclic-selection-sdk237-win-fc13';transfer=b/'git-transfers/cyclic-selection-sdk237-win-fc13';rootsha='e6ed1b43c96e0ff69492ce19ba6106013188ca27';pulsesha='446e17ea4e900cae63db9158f34e85d7992046ab';env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
def git(repo,*args,data=None):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','submodule.recurse=false','-C',str(repo),*args],input=data,stderr=subprocess.PIPE,timeout=120,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
def raw(v):return(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def digest(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def tree(repo,sha):
 result={}
 for item in git(repo,'ls-tree','-r','-z',sha).split(b'\0'):
  if item:
   header,name=item.split(b'\t',1);mode,kind,oid=header.decode().split();result[name.decode()]=(mode,kind,oid)
 return result
try:
 assert source.exists()and not controls.exists();os.environ.update(env);assert git(source,'rev-parse','HEAD').decode().strip()==rootsha;root_tree=tree(source,rootsha);roles={n:o for n,(m,k,o)in root_tree.items()if m=='160000'};records=[];namespace={}
 for role,sha in [('root',rootsha),*roles.items()]:
  repo=source if role=='root'else source/role;assert git(repo,'rev-parse','HEAD').decode().strip()==sha;entries=tree(repo,sha);count=0
  for folder,children,files in os.walk(repo,followlinks=False):
   children[:]=[n for n in children if n!='.git'and not(role=='root'and(Path(folder)/n).relative_to(source).as_posix()in roles)]
   for name in [*children,*files]:assert not(Path(folder)/name).is_symlink()and not(Path(folder)/name).is_junction()
   for name in files:
    if name=='.git':continue
    p=Path(folder)/name;local=p.relative_to(repo).as_posix();mode,kind,oid=entries[local];data=p.read_bytes();assert kind=='blob'and hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid;namespace[p.relative_to(source).as_posix()]=dict(git_mode=mode,git_blob=oid,bytes=len(data),sha256=hashlib.sha256(data).hexdigest());count+=1
  assert not git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip();records.append(dict(role=role,commit=sha,files=count,transport='exact-object filtered Git fetch'))
 sys.path.insert(0,str(source));from Scripts.StructTrain.TimeLearner.runtime import source_closure
 from Scripts.StructTrain.TimeLearner.collector_provenance import capture_git_case_inventory
 from Scripts.StructTrain.TimeLearner.native_preparation import _layout
 closure=source_closure(source);assert closure['Libraries/Nmsdk-PulseLib']['head']==pulsesha and all(not v['status']for v in closure.values())
 original=b/'prepare-cyclic-sdk237-fc13.py';match=re.search(r"cohort=json.loads\(r'''(.*?)'''\);inventory=",original.read_text(),re.S);assert match;cohort=json.loads(match.group(1));inventory=capture_git_case_inventory(source,selections=cohort['selections']);layout=_layout(inventory,cohort['selected_ids'],cohort['runplan'],cohort['partitions']);assert layout['counts']==dict(selected_cases=237,leaf_gates=4)and len(set(cohort['selected_ids']))==237
 profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026';spec=json.loads((b/'controls/physical-threshold-DATA3-sdk43-win-dg21/build-specification.json').read_bytes());namespace_blob=git(source,'hash-object','-w','--stdin',data=raw(namespace)).decode().strip();spec.update(source_root=str(source),source_commit=rootsha,namespace_git_blob=namespace_blob,expected_source_files=len(namespace),build_root=str(b/'build-cyclic-selection-sdk237-win-fc13'),runtime_root=str(b/'runtime-cyclic-selection-sdk237-win-fc13'),output_root=str(b/'jobs/windows-cyclic-selection-sdk237-build-fc13'),worker_sha256=digest(profile/'sdk-build.py'),profile_sha256={n:digest(profile/n)for n in ['vcpkg.json','triplets/x64-windows-tl.cmake']});assert all(not Path(spec[k]).exists()for k in ['build_root','runtime_root','output_root']);assert digest(Path(spec['installed_dependencies'])/'vcpkg/status')==spec['installed_status_sha256'];spec_blob=git(source,'hash-object','-w','--stdin',data=raw(spec)).decode().strip()
 controls.mkdir();git(controls,'init','-q')
 for k,v in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(controls,'config',k,v)
 (controls/'.gitattributes').write_bytes(b'* -text\n')
 for n,v in [('namespace.json',namespace),('build-specification.json',spec),('cohort.json',cohort),('cohort-source-inventory.json',inventory),('cohort-layout.json',layout),('source-closure.json',closure),('git-delivery.json',dict(root=rootsha,pulse=pulsesha,records=records)),('original-preparation-failure.json',json.loads((transfer/'exception.json').read_bytes()))]:(controls/n).write_bytes(raw(v))
 (controls/'prepare.py').write_bytes(original.read_bytes());(controls/'resume.py').write_bytes(Path(__file__).read_bytes());git(controls,'add','-f','.');git(controls,'commit','-qm','Declare unchanged237 selected gates with production subset-layout validation');assert git(controls,'rev-parse','HEAD:namespace.json').decode().strip()==namespace_blob and git(controls,'rev-parse','HEAD:build-specification.json').decode().strip()==spec_blob;git(controls,'bundle','create',str(controls/'controls.bundle'),'--all')
 result=dict(prepared=True,started=False,source=str(source),root=rootsha,pulse=pulsesha,namespace_files=len(namespace),repositories=len(records),namespace_blob=namespace_blob,specification_blob=spec_blob,controls=str(controls),controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),controls_bundle=dict(path=str(controls/'controls.bundle'),sha256=digest(controls/'controls.bundle'),bytes=(controls/'controls.bundle').stat().st_size),launch_script=str(profile/'launch-sdk-build.ps1'),attempt='windows-cyclic-selection-sdk237-build-fc13',expected_cpp_tests=237,recognized_source_cases=inventory['count'],selected_test_ids_unchanged=True,production_layout_verified=True,source_closure=closure,build_specification=spec,scientific_worker_admitted=False);(transfer/'resumed-preparation.json').write_bytes(raw(result));print(json.dumps(result))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),stderr=getattr(e,'stderr',b'').decode(errors='replace')[-2000:],traceback=traceback.format_exc(),build_started=False)))
