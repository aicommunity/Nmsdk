from pathlib import Path
import ast,os
m=ast.parse((Path(os.environ['TEMP'])/'tl_windows_apply_retired_build_caches_20261206.py').read_text('utf-8-sig'));s=next(ast.literal_eval(n.value)for n in m.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='S'for t in n.targets))
for i,l in enumerate(s.splitlines(),1):
 if 35<=i<=48:print(i,l)
