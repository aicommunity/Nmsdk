from pathlib import Path
import os,ast
p=Path(os.environ['TEMP'])/'tl-dispatch-win8-audited-Ns-Cpair-recognition-20261201.py'
s=p.read_text('utf-8');old="j='branch-ns-cpair-recognition-win8-20261201'";new="j='branch-ns-cpair-recognition-win8-20261201-r2'"
assert s.count(old)==1;s=s.replace(old,new,1);ast.parse(s)
exec(compile(s,str(p),'exec'))
