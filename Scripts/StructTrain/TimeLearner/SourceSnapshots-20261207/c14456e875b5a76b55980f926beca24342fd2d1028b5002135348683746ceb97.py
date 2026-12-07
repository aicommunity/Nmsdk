import sys,os,json,hashlib,subprocess,ast
from pathlib import Path
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
old=T/'tl-previous-full-SDK-control-20261204';q=json.loads((old/'request.json').read_bytes());w=(old/'worker.py').read_text('utf8')
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();pulse=subprocess.check_output(['git','-C','E:/Science-Repo/pulselib-classic-stale-routing-20261204','rev-parse','HEAD'],text=True).strip()
commits={**q['source_commits'],'.':head,'Libraries/Nmsdk-PulseLib':pulse}
links={line.split('\t',1)[1]:line.split()[2] for line in subprocess.check_output(['git','-C',str(R),'ls-tree','-r',head],text=True).splitlines()if line.startswith('160000 ')}
assert all(links[k]==v for k,v in commits.items()if k!='.')
job='M40-classic-source-routing-full-SDK-20261204-r1';D=T/(job+'-controls');assert not D.exists();D.mkdir()
root_old=json.loads((old/'root-projection.json').read_bytes());paths=subprocess.check_output(['git','-C',str(R),'ls-tree','-r','--name-only',head],text=True).splitlines()
root_prefixes=sorted(set(root_old['prefixes'])|{p for p in paths if p.startswith(('Tests/','Scripts/','cmake/'))and Path(p).suffix.lower()in('.py','.json','.cpp','.h','.hpp','.c','.cmake','.txt','.in','.ini','.xml','.yaml','.yml')})
pulse_prefixes=json.loads((old/'Pulse-projection.json').read_bytes())['prefixes']+['Core/TimeLearner/LegacyClassicRouting.md']
bin_prefixes=json.loads((old/'Bin-projection.json').read_bytes())['prefixes']
records={}
for tag,repo,sha,prefix in [('root',R,head,root_prefixes),('Pulse',Path('E:/Science-Repo/pulselib-classic-stale-routing-20261204'),pulse,pulse_prefixes),('Bin',Path('E:/Science-Repo/nmsdk-bin-script-retirement'),commits['Bin'],bin_prefixes)]:
 p=build_projection(repo,sha,prefix,D/(tag+'.pack'));p['pack']['path']=tag+'.pack';(D/(tag+'-projection.json')).write_text(json.dumps(p,indent=2)+'\n','utf8');records[tag]=dict(commit=sha,files=p['selected_files'],pack=p['pack'])
q.update(job_id=job,unit='tl-'+job,home_root='/home/user/TimeLearnerSdkBuilds/classic-source-routing-20261204-r1',registry_root='/media/user/Data/TimeLearnerRefactor',old_sdk='/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/source',minimum_home_free_bytes=32*1024**3,maximum_home_output_bytes=3*1024**3,source_commits=commits,purpose='Full native CMake rebuild from exact candidate Root and PulseLib commits, before accepting the Classic legacy stale-source correction. Frozen old SDK, resources and image recipes stay unchanged. Real growth Ns/Rs acceptance is separate; no scientific Train or general A/L re-audit is credited.')
w=w.replace("native_acceptance='pending12-case gate and4 reader tests'","native_acceptance='pending exact Classic Ns/Rs growth-routing gate and affected-mode checks'")
ast.parse(w);(D/'worker.py').write_text(w,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
(T/'tl-routing-full-SDK-prepared-20261204.json').write_text(json.dumps(dict(job=job,projections=records,home_root=q['home_root'],control_directory=str(D),dispatched=False),indent=2),'utf8')
print(json.dumps(dict(job=job,projections=records,dispatched=False)))
