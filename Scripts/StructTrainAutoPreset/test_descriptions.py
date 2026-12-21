from pathlib import Path, PureWindowsPath
import runpy,hashlib,json,re
ctx=runpy.run_path('Scripts/StructTrainAutoPreset/descriptions.py')
ps=ctx['projects']
root=ctx['root']
for p,b in ctx['generated'].items():assert p.read_bytes().replace(b'\r\n',b'\n')==b.replace(b'\r\n',b'\n'),p
for p in ps:
 name=ctx['val'](ctx['load'](p),'ProjectDescriptionFileName')
 assert name==('Description.rtf' if p.parent.parent==ctx['classic'] else 'README.md'),p
 assert p.with_name(name).exists(),p
for item in ctx['manifest']['verbatim_configs']:
 f=ctx['classic']/PureWindowsPath(item['path'])
 assert hashlib.sha256(f.read_bytes()).hexdigest()==item['sha256'],f
for name in ['epoch-51-61','iris-mean']:
 for k,h in ctx['runs'][name+'-r1']['files'].items():
  b=(ctx['auto']/name/k).read_bytes()
  if k=='project.ini':b=b.replace(b'README.md',b'Description.rtf')
  assert hashlib.sha256(b).hexdigest()==h,(name,k)
print('22 archive files intact. Two prepared experiments match the original inputs.')
out=root.parents[1]/'Reports/StructTrainAutoPreset/_work/projects.txt'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(''.join(str(p.resolve())+'\n' for p in ps),encoding='utf8')

