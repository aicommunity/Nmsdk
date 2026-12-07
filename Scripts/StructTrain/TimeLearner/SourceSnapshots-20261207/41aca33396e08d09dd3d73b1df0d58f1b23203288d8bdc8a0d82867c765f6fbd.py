from pathlib import Path
import subprocess,os,json
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']);env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GCM_INTERACTIVE':'never'}
def git(*args):
 p=subprocess.run(['git','-c','submodule.recurse=false','-C',str(R),*args],capture_output=True,text=True,env=env,timeout=60)
 if p.returncode:raise ValueError(str(args)+':'+p.stdout[-1200:]+p.stderr[-1200:])
 return p.stdout.strip()
assert git('branch','--show-current')=='codex/timelearner-final-classic-fast-20261205'
git('diff','--check');old=json.loads(git('show','HEAD:Docs/StructTrain/TimeLearner/script_migration.json'));new=json.loads((R/'Docs/StructTrain/TimeLearner/script_migration.json').read_bytes());keys=('repository','old_path','archive_commit','blob_sha1','content_sha256','bytes','action','replacement');assert [[{k:x.get(k)for k in keys}for x in old[name]]for name in ('retired_files','moved_files')]==[[{k:x.get(k)for k in keys}for x in new[name]]for name in ('retired_files','moved_files')]
child='74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93';git('update-index','--cacheinfo','160000,'+child+',Bin');git('add','--','Docs/Audit','Docs/StructTrain/TimeLearner','Scripts/StructTrain/TimeLearner/README.ru.md');git('diff','--cached','--check');staged=git('diff','--cached','--name-only').splitlines();assert all(p=='Bin'or p.startswith(('Docs/Audit/','Docs/StructTrain/TimeLearner/'))or p=='Scripts/StructTrain/TimeLearner/README.ru.md'for p in staged)
git('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-m','Preserve final source and CLI evidence; repair historical script retrieval links');sha=git('rev-parse','HEAD');v=dict(root=sha,parent=git('rev-parse','HEAD^'),Bin=child,changed_paths=len(staged),source_record_bindings_unchanged=467,heavy_data_added=False,primary_manifests_external=True,whole_plan_complete=False);(T/'tl-final-source-and-script-links-root-candidate-20261205.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
