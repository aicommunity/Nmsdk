from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback,unittest
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2);f.write('\n')
def git(repo,*a,raw=None):
 r=subprocess.run(['git','-C',str(repo),*a],input=raw,capture_output=True,timeout=180,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'});assert r.returncode==0,r.stderr.decode();return r.stdout
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 p=json.loads((c/'projection.json').read_bytes());packet=(c/'actor.pack').read_bytes();assert(len(packet),hashlib.sha256(packet).hexdigest())==(p['pack']['bytes'],p['pack']['sha256'])
 actor=Path(q['actor']);assert not actor.exists();actor.mkdir();git(actor,'init','--quiet');git(actor,'index-pack','--stdin','--promisor',raw=packet);(actor/'.git/shallow').write_bytes((p['commit']+'\n').encode())
 for a in [('config','core.repositoryformatversion','1'),('config','extensions.partialClone','source-packet'),('config','remote.source-packet.promisor','true'),('config','remote.source-packet.url','file:///nonexistent-offline-source-packet'),('config','core.autocrlf','false'),('config','gc.auto','0'),('config','maintenance.auto','false'),('sparse-checkout','init','--no-cone'),('sparse-checkout','set','--no-cone','!/*',*('/'+v for v in p['prefixes'])),('-c','submodule.recurse=false','checkout','--detach',p['commit'])]:git(actor,*a)
 for name,row in p['inventory'].items():
  if not any(name.startswith(v)if v.endswith('/')else name==v for v in p['prefixes']):continue
  raw=(actor/name).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(row['bytes'],row['sha256'])
 assert not git(actor,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 sys.path.insert(0,str(actor));from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 before=_source_snapshot(actor,p['commit']);write(out/'source-before.json',before)
 modules=['test_external_disk_reservations','test_resource_reservations','test_existing_reservations','test_resource_budgets','test_managed_unit_reservations','test_git_source_projection']
 suite=unittest.defaultTestLoader.loadTestsFromNames(['Scripts.StructTrain.TimeLearner.tests.'+v for v in modules])
 with(out/'unittest.log').open('x',encoding='utf8')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 proof=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),modules=modules,real_separate_filesystems=True)
 write(out/'tests.json',proof);assert result.testsRun>=25 and not result.skipped and not result.errors and not result.failures
 assert _source_snapshot(actor,p['commit'])==before
 write(out/'source-after.json',before);write(out/'terminal.json',dict(execution='completed',validity='valid',actor=str(actor),actor_commit=p['commit'],**proof,scientific_or_native_SDK_admission=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
