from pathlib import Path
import os,sys,json,subprocess,ast
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']);sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
H=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
names=subprocess.check_output(['git','-C',str(R),'ls-tree','-r','--name-only',H,'--','Scripts'],text=True).splitlines()
selected=[n for n in names if n.endswith('.py')]+['AGENTS.md']
P=T/('TimeLearner-frozen-cadence-Python-'+H[:12]+'-20261201.pack')
v=build_projection(R,H,selected,P)
for n in selected:
 if n.endswith('.py'):ast.parse(subprocess.check_output(['git','-C',str(R),'show',H+':'+n]),feature_version=(3,10))
(T/'tl-frozen-cadence-actor-projection-20261201.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
(T/'tl-frozen-cadence-actor-packpath-20261201.json').write_text(json.dumps(dict(path=str(P),commit=H,bytes=P.stat().st_size))+'\n','utf8')
print(json.dumps(dict(commit=H,selected_python=sum(n.endswith('.py')for n in selected),pack=v['pack'],path=str(P))))
