from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def load(p):return json.loads(p.read_bytes())
def git(*a,input=None):
 r=subprocess.run(['git','-C',str(source),*a],input=input,capture_output=True,timeout=120,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
 assert r.returncode==0,r.stderr.decode(errors='replace');return r.stdout
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 packet=Path(q['packet']);r=load(packet/'projection.json');source=Path(q['source']);assert source.parent==Path('/home/user/Nmsdk-operators')and source.parent.resolve()==source.parent and not source.exists()
 packed=(packet/'source.pack').read_bytes();assert r['commit']==q['commit']and len(packed)==r['pack']['bytes']and hashlib.sha256(packed).hexdigest()==r['pack']['sha256'];source.mkdir();git('init','--quiet')
 git('index-pack','--stdin','--promisor',input=packed);(source/'.git/shallow').write_bytes((r['commit']+'\n').encode())
 for a in [('config','core.repositoryformatversion','1'),('config','extensions.partialClone','origin'),('config','remote.origin.promisor','true'),('config','remote.origin.url','https://github.com/aicommunity/Nmsdk.git'),('config','core.autocrlf','false'),('config','gc.auto','0'),('config','maintenance.auto','false'),('sparse-checkout','init','--no-cone'),('sparse-checkout','set','--no-cone','!/*','/Scripts/','/AGENTS.md'),('-c','submodule.recurse=false','checkout','-b','codex/physical-export-approved-root-fr1189',r['commit'])]:git(*a)
 assert git('rev-parse','--show-toplevel').decode().strip()==str(source)and git('status','--porcelain','--untracked-files=all','--ignore-submodules=all')==b''
 count=0
 for name,row in r['inventory'].items():
  wanted=any(name.startswith(p)if p.endswith('/')else name==p for p in r['prefixes'])
  if not wanted:continue
  p=source/name;assert p.is_file()and not p.is_symlink();raw=p.read_bytes();assert len(raw)==row['bytes']and hashlib.sha256(raw).hexdigest()==row['sha256']and git('cat-file','blob',row['git_blob'])==raw;count+=1
 assert count==r['selected_files'];sys.path.insert(0,str(source))
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 snapshot=_source_snapshot(source,r['commit']);write(out/'source-snapshot.json',snapshot)
 write(out/'terminal.json',dict(execution='completed',validity='valid',source=str(source),commit=r['commit'],selected_files_verified=count,Git_policy_blobs_included=True,shallow_root_explicit=True,SDK_gitlinks_materialized_or_verified=False,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
