from pathlib import Path
import os,ast
p=Path(os.environ['TEMP'])/'tl-current-Rs-cadence-timing-20261201.py'
s=p.read_text(encoding='utf-8');old='RsCadencePartialTiming-20261201.json'
assert s.count(old)==1
s=s.replace(old,'RsCadencePartialTiming-20261201-snapshot3.json')
ast.parse(s,feature_version=(3,10))
exec(compile(s,str(p), 'exec'))
