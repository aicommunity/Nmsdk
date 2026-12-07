from pathlib import Path
import ast,hashlib,json,os,subprocess,sys
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');P=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-legacy-lifecycle-bool/pulselib');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
old=T/'tl-previous-full-SDK-control-20261204';q=json.loads((old/'request.json').read_bytes());w=(old/'worker.py').read_text('utf8')
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();pulse=subprocess.check_output(['git','-C',str(P),'rev-parse','HEAD'],text=True).strip()
links={line.split('\t',1)[1]:line.split()[2]for line in subprocess.check_output(['git','-C',str(R),'ls-tree','-r',head],text=True).splitlines()if line.startswith('160000 ')}
commits={**q['source_commits'],'.':head,'Libraries/Nmsdk-PulseLib':pulse,'Bin':links['Bin']};assert all(links[k]==v for k,v in commits.items()if k!='.')
job='M40-legacy-lifecycle-bool-full-SDK-20261205-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir()
root_old=json.loads((old/'root-projection.json').read_bytes());paths=subprocess.check_output(['git','-C',str(R),'ls-tree','-r','--name-only',head],text=True).splitlines()
root_prefixes=sorted(set(root_old['prefixes'])|{p for p in paths if p.startswith(('Tests/','Scripts/','cmake/'))and Path(p).suffix.lower()in('.py','.json','.cpp','.h','.hpp','.c','.cmake','.txt','.in','.ini','.xml','.yaml','.yml')})
pulse_prefixes=sorted(set(json.loads((old/'Pulse-projection.json').read_bytes())['prefixes'])|{'Core/TimeLearner/LegacyClassicRouting.md','Core/TimeLearner/LegacyLifecycleDiagnostics.md'})
bin_prefixes=json.loads((old/'Bin-projection.json').read_bytes())['prefixes'];records={}
for tag,repo,sha,prefix in [('root',R,head,root_prefixes),('Pulse',P,pulse,pulse_prefixes),('Bin',Path('E:/Science-Repo/nmsdk-bin-integrate-20261205'),commits['Bin'],bin_prefixes)]:
 p=build_projection(repo,sha,prefix,D/(tag+'.pack'));p['pack']['path']=tag+'.pack';(D/(tag+'-projection.json')).write_bytes((json.dumps(p,indent=2)+'\n').encode());records[tag]=dict(commit=sha,selected_files=p['selected_files'],pack=p['pack'])
q.update(job_id=job,unit='tl-'+job,home_root='/home/user/TimeLearnerSdkBuilds/legacy-lifecycle-bool-20261205-r2',registry_root='/media/user/Data/TimeLearnerRefactor',old_sdk='/home/user/TimeLearnerSdkBuilds/classic-source-routing-20261204-r1/source',minimum_home_free_bytes=24*1024**3,maximum_home_output_bytes=6*1024**3,source_commits=commits,purpose='Full native CMake rebuild of the scoped8-branch legacy lifecycle bool correction with declared12 real-component tests and existing healthy reset controls. No scientific retraining or general A/L re-audit; old SDKs, resources and runtimes stay immutable.')
assert w.count("native_acceptance='pending12-case gate and4 reader tests'")==1
w=w.replace("native_acceptance='pending12-case gate and4 reader tests'","native_acceptance='pending declared12 legacy lifecycle cases and affected healthy reset controls'")
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode());q['worker_sha256']=hashlib.sha256(w.encode()).hexdigest();(D/'request.json').write_bytes((json.dumps(q,indent=2)+'\n').encode())
(T/'tl-legacy-lifecycle-full-SDK-prepared-20261205-r2.json').write_bytes((json.dumps(dict(job=job,projections=records,home_root=q['home_root'],control_directory=str(D),dispatched=False),indent=2)+'\n').encode())
print(json.dumps(dict(job=job,root=head,pulse=pulse,Bin=commits['Bin'],projection_files={k:v['selected_files']for k,v in records.items()},dispatched=False)))
