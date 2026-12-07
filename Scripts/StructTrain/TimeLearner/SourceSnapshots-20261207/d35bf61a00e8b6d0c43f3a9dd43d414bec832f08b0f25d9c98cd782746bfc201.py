from pathlib import Path
import ast,os
T=Path(os.environ['TEMP']).resolve();p=T/'tl-dispatch-M40-BranchNs32-cache-publication-20261203.py';t=ast.parse(p.read_text('utf8'));nodes=[n for n in ast.walk(t)if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='worker'for x in n.targets)]
for n in nodes:
 try:s=ast.literal_eval(n.value)
 except ValueError:continue
 print('\n'.join(s.splitlines()[:100])[:12000])
