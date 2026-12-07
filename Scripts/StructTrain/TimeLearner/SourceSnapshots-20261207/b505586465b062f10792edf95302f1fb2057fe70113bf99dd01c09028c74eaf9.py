from pathlib import Path
import importlib.util,json,os,subprocess,sys
sys.dont_write_bytecode=True;os.environ['GIT_NO_LAZY_FETCH']='1'
c=Path(sys.argv[1]).resolve(strict=True);q=json.loads((c/'request.json').read_bytes());out=Path(q['output'])/'source-proof';out.mkdir()
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
def write(name,value):(out/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
assert file_record(c/'git_source_restore.py')['sha256']==q['helper_sha256']and file_record(c/'source-declaration.json')['sha256']==q['declaration_sha256']
marker=json.loads((Path(q['data_root'])/'data.root.json').read_bytes());assert marker['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
spec=importlib.util.spec_from_file_location('source_restore_bound',c/'git_source_restore.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
decl=json.loads((c/'source-declaration.json').read_bytes());assert decl['kind']=='timelearner_full_native_SDK_source_declaration'and decl['schema_version']==2 and set(decl['variants'])=={'candidate'};results={}
def git(directory,*args,raw=None):
 r=subprocess.run(['git','-C',str(directory),'-c','core.autocrlf=false','-c','gc.auto=0','-c','maintenance.auto=false',*args],input=raw,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=300,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
 assert r.returncode==0,r.stderr.decode(errors='replace')[-1500:];return r.stdout
for variant,target in q['sources'].items():
 sdk=Path(target);assert sdk.parent==Path(q['worker_root'])and not sdk.exists();expected={};repos=[]
 for row in decl['variants'][variant]:
  relative=row['relative'];repository=sdk if relative=='root'else sdk/relative
  repos.append(m.restore_repository(repository,row['projection'],Path(q['packet_root']),git_command=git))
  for name,r in row['projection']['inventory'].items():
   if m.selected(name,row['projection']['prefixes']):expected[name if relative=='root'else relative+'/'+name]=dict(size=r['bytes'],sha256=r['sha256'])
 actual={}
 for folder,dirs,files in os.walk(sdk):
  dirs[:]=[n for n in dirs if n!='.git']
  for name in files:
   if name=='.git':continue
   p=Path(folder)/name;r=file_record(p);actual[p.relative_to(sdk).as_posix()]=dict(size=r['size'],sha256=r['sha256'])
 assert actual==expected
 write(variant+'-source-namespace.json',actual);write(variant+'-source-closure.json',source_closure(sdk));results[variant]=dict(files=len(actual),repositories=repos)
write('terminal.json',dict(execution='completed',validity='exact_Git_source_projections_materialized',variants=results,new_Train=False,native_runtime_built=False,scientific_worker_admitted=False))
