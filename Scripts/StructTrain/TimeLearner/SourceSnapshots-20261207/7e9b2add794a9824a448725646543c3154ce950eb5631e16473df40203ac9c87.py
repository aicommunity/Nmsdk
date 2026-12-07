from pathlib import Path
import collections,concurrent.futures,datetime,json,os,stat,subprocess,time
T=Path(os.environ['TEMP']).resolve(strict=True)
names=['.nmsdk-git-cache','nmsdk-accepted-integration-20261205','nmsdk-asymrm-script-closure-20261203','nmsdk-axone-review','nmsdk-axone-timelearner','nmsdk-bin-final-script-retirement-20261205','nmsdk-bin-integrate-20261205','nmsdk-bin-script-retirement','nmsdk-capacitance-acceptance','nmsdk-final-script-retirement-20261205','nmsdk-physical-before-history-sdk','nmsdk-probe-budget-boundary','pulselib-capacitance-acceptance','pulselib-classic-stale-routing-20261204','pulselib-export-memory','pulselib-physical-before-history','rdk-class-image-portability','TimeLearner-Documents','nmsdk-git']
roots=[Path('E:/Science-Repo')/n for n in names]
def command(args,cwd):
    p=subprocess.run(args,cwd=cwd,capture_output=True,timeout=60,env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0','GIT_NO_LAZY_FETCH':'1'})
    if p.returncode: return dict(returncode=p.returncode,error=p.stderr.decode('utf8',errors='replace')[-600:])
    return p.stdout.decode('utf8',errors='replace').strip()
def one(root):
    row=dict(path=str(root),exists=root.exists())
    if not root.exists():return row
    st=root.lstat();row.update(attributes=getattr(st,'st_file_attributes',0),reparse=bool(getattr(st,'st_file_attributes',0)&1024),top=[])
    for p in root.iterdir():
        z=p.lstat();row['top'].append(dict(name=p.name,directory=p.is_dir(),bytes=z.st_size,attributes=getattr(z,'st_file_attributes',0)))
    if(root/'.git').exists()or(root/'HEAD').exists()and(root/'objects').is_dir():
        meta={k:command(['git',*args],root)for k,args in{
            'toplevel':['rev-parse','--show-toplevel'],'gitdir':['rev-parse','--absolute-git-dir'],'common':['rev-parse','--git-common-dir'],'HEAD':['rev-parse','HEAD'],'branch':['branch','--show-current'],'worktrees':['worktree','list','--porcelain'],'origin':['remote','get-url','origin'],'refs':['for-each-ref','--format=%(refname) %(objectname)','refs/heads','refs/stash']}.items()}
        raw=command(['git','status','--porcelain=v1','--untracked-files=no'],root)
        if isinstance(raw,str):meta['tracked_status']=dict(count=len(raw.splitlines()),by_status=dict(collections.Counter(l[:2]for l in raw.splitlines())),first20=raw.splitlines()[:20])
        else:meta['tracked_status']=raw
        if isinstance(meta['common'],str):
            common=Path(meta['common']);common=common if common.is_absolute()else root/common
            row['common_resolved']=str(common.resolve())
            alternate=common/'objects/info/alternates';row['alternates']=alternate.read_text('utf8').splitlines()if alternate.is_file()else[]
        row['git']=meta
    return row
with concurrent.futures.ThreadPoolExecutor(4)as pool:rows=list(pool.map(one,roots))
dest=Path('E:/OneDrive/Science/AI/AIMI/Doktorat-TimeLearner')
out=dict(kind='timelearner_local_storage_and_Git_inventory',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),roots=rows,destination=dict(path=str(dest),exists=dest.exists(),children=[dict(name=p.name,directory=p.is_dir(),bytes=p.stat().st_size)for p in dest.iterdir()]if dest.is_dir()else[]))
p=T/'tl-cleanup-local-Git-inventory-20261206.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
for r in rows:
    g=r.get('git',{});print(json.dumps(dict(path=r['path'],exists=r['exists'],HEAD=g.get('HEAD'),branch=g.get('branch'),common=r.get('common_resolved'),tracked_changes=g.get('tracked_status',{}).get('count'),top_items=len(r.get('top',[])),alternates=r.get('alternates',[])),ensure_ascii=False))
print('destination:',json.dumps(out['destination'],ensure_ascii=False))
