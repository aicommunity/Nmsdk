from pathlib import Path
import os,ast
p=Path(os.environ['TEMP'])/'tl-dispatch-Elder-Ns-length8-pair-20261201.py'
s=p.read_text(encoding='utf-8');old="j='Elder-ClassicNs-quarter-length8-pair-20261201'"
assert s.count(old)==1
s=s.replace(old,"j='Elder-ClassicNs-quarter-length8-pair-20261201-r2'")
ast.parse(s,feature_version=(3,10))
exec(compile(s,str(p),'exec'))
