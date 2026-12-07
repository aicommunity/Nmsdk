from pathlib import Path
import base64,hashlib,json,os,subprocess,sys
payload=json.loads('{"root": "fbf52dbb33a7ed7284826559e0ceb9c23e0a65ff", "seed_root": "80059519dc15b9bd23c22456bf166a3903d7cec7", "pack_sha256": "930c3c3c7be9d0fa13bf83e1ad52b1bcafb8254f3393974d51d2f380de9eb31c", "pack_bytes": 111396, "changed_scripts": ["Scripts/StructTrain/TimeLearner/native_pipeline_worker.py", "Scripts/StructTrain/TimeLearner/recorded_diagnostic_matrix.py"], "base": "C:/Projects/TimeLearnerWorker", "seed": "C:/Projects/TimeLearnerWorker/source-json-transport-a1"}')
base=Path(payload['base']);seed=Path(payload['seed']);source=base/'source-diagnostic-memory-a1';sha=payload['root'];raw=b''.join((base/'git-transfers/diagnostic-memory-actor-a2'/('part-'+str(i)+'.pack')).read_bytes() for i in range(4));env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1');sys.dont_write_bytecode=True
kwargs={'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}
def git(repo,*args,**more):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],stderr=subprocess.PIPE,env=env,timeout=90,**kwargs,**more)
try:
 assert hashlib.sha256(raw).hexdigest()==payload['pack_sha256'] and git(seed,'rev-parse','HEAD').decode().strip()==payload['seed_root']
 assert not git(seed,'status','--porcelain','--ignore-submodules=all').strip() and not source.exists();source.mkdir();git(source,'init','-q');git(source,'config','core.autocrlf','false');git(source,'config','gc.auto','0');git(source,'config','maintenance.auto','false')
 seed_git=Path(git(seed,'rev-parse','--absolute-git-dir').decode().strip());info=source/'.git/objects/info';info.mkdir(exist_ok=True);(info/'alternates').write_bytes((str(seed_git/'objects').replace('\\','/')+'\n').encode('utf-8'))
 git(source,'index-pack','--stdin',input=raw);(source/'.git/shallow').write_text(sha+'\n');git(source,'update-ref','refs/heads/codex/diagnostic-memory-actor',sha);git(source,'symbolic-ref','HEAD','refs/heads/codex/diagnostic-memory-actor');git(source,'read-tree',sha)
 paths=git(source,'ls-files','-z').split(b'\0');paths=[p for p in paths if p];git(source,'update-index','--skip-worktree','-z','--stdin',input=b'\0'.join(paths)+b'\0')
 changed=set(payload['changed_scripts']);selected=[]
 for encoded in paths:
  name=encoded.decode('utf-8');old=seed/name
  if ((name.startswith('Scripts/') and (old.is_file() or name in changed)) or name in ('.gitignore','.gitattributes','.gitmodules')):selected.append(encoded)
 data=b'\0'.join(selected)+b'\0';git(source,'update-index','--no-skip-worktree','-z','--stdin',input=data);git(source,'checkout-index','--force','-z','--stdin',input=data)
 assert git(source,'rev-parse','HEAD').decode().strip()==sha and not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
 print(json.dumps(dict(prepared=True,source=str(source),source_root=sha,seed=str(seed),seed_root=payload['seed_root'],Git_pack_sha256=payload['pack_sha256'],materialized_files=len(selected),SDK_gitlinks_materialized_or_verified=False,scope='Exact Git Python projection only; immutable native SDK/runtime not modified',scientific_verdict=None)))
except Exception as e:
 print(json.dumps(dict(prepared=False,reason=str(e),traceback=__import__('traceback').format_exc())));raise SystemExit(1)
