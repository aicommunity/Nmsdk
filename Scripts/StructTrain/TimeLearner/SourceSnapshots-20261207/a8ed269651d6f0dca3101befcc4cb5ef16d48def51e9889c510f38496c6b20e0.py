def prepare_actor(destination, transport):
 from pathlib import Path
 import hashlib,json,os,subprocess
 p=Path(destination);t=Path(transport);m=json.loads((t/'manifest.json').read_bytes());b=(t/'source.pack').read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(m['pack']['bytes'],m['pack']['sha256']);assert not p.exists();p.mkdir(parents=True)
 env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1')
 def git(*a,input=None):
  r=subprocess.run(['git','-C',str(p),'-c','gc.auto=0',*a],input=input,capture_output=True,env=env,timeout=90);assert r.returncode==0,(a,r.stderr.decode(errors='replace'));return r.stdout
 git('init','-b','codex/native-data-actor-fr1037');git('config','core.autocrlf','false');git('config','core.eol','lf');git('config','core.repositoryformatversion','1');git('config','remote.origin.url','https://github.com/aicommunity/Nmsdk.git');git('config','remote.origin.promisor','true');git('config','remote.origin.partialclonefilter','blob:none');git('config','extensions.partialclone','origin');git('config','maintenance.auto','false');answer=git('index-pack','--stdin',input=b).decode().strip().split()[-1];(p/'.git/objects/pack'/('pack-'+answer+'.promisor')).write_bytes(b'');(p/'.git/shallow').write_text(m['commit']+'\n');git('update-ref','refs/heads/codex/native-data-actor-fr1037',m['commit']);assert Path(git('rev-parse','--show-toplevel').decode().strip()).resolve()==p.resolve();git('sparse-checkout','init','--cone');git('sparse-checkout','set','Scripts');git('read-tree','-mu','HEAD');assert Path(git('rev-parse','--show-toplevel').decode().strip()).resolve()==p.resolve()
 for name,row in m['scope'].items():
  data=(p/name).read_bytes();assert(len(data),hashlib.sha256(data).hexdigest())==(row['bytes'],row['sha256']),(name,'source bytes differ')
 assert not git('status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip();return dict(path=str(p),commit=m['commit'],script_files=len(m['scope']),pack_sha256=m['pack']['sha256'],shallow_boundary=m['commit'])
