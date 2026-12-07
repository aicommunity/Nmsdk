from pathlib import Path
import hashlib,json,os,runpy,subprocess,sys
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1';c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());old=Path(q['source_packets']);p=json.loads((old/'projection.json').read_bytes());packet=(old/'actor.pack').read_bytes()
assert(len(packet),hashlib.sha256(packet).hexdigest())==(p['pack']['bytes'],p['pack']['sha256'])and p['commit']==q['actor_commit']
def git(repo,*a,raw=None):
 r=subprocess.run(['git','-C',str(repo),*a],input=raw,capture_output=True,timeout=180,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'});assert r.returncode==0,r.stderr.decode();return r.stdout
actor=Path(q['actor']);assert not actor.exists();actor.mkdir();git(actor,'init','--quiet');git(actor,'index-pack','--stdin','--promisor',raw=packet);(actor/'.git/shallow').write_bytes((p['commit']+'\n').encode())
for a in [('config','core.repositoryformatversion','1'),('config','extensions.partialClone','source-packet'),('config','remote.source-packet.promisor','true'),('config','remote.source-packet.url','file:///nonexistent-offline-source-packet'),('config','core.autocrlf','false'),('config','gc.auto','0'),('config','maintenance.auto','false'),('sparse-checkout','init','--no-cone'),('sparse-checkout','set','--no-cone','!/*',*('/'+v for v in p['prefixes'])),('-c','submodule.recurse=false','checkout','--detach',p['commit'])]:git(actor,*a)
for name,row in p['inventory'].items():
 if not any(name.startswith(v)if v.endswith('/')else name==v for v in p['prefixes']):continue
 raw=(actor/name).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(row['bytes'],row['sha256'])
assert not git(actor,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
runpy.run_path(str(c/'parent.py'),run_name='__main__')
