from pathlib import Path
import shutil,subprocess,re,time,json,hashlib
cfg=Path("Bin/Configs/StructTrainAutoPreset")
root=Path("Reports/StructTrainAutoPreset/_work/traces").resolve()
rt=root/'runtime'
rt.mkdir(exist_ok=True,parents=True)
src=Path('Bin/Platform/Win')
for f in [src/'NeuroModelerConsole.exe',*src.glob('*.dll')]:
 if not (rt/f.name).exists():shutil.copyfile(f,rt/f.name)
(rt/'NeuroModelerConsole.ini').write_text((src/'NeuroModelerConsole.ini').read_text().replace('DebugMode=0','DebugMode=1'))
import sys
for key in sys.argv[1:]:
 p=root/key
 shutil.copytree(cfg/('learner-'+key.split('_')[0]),p)
 for fname in ['project.ini','Parameters_00.xml','Model_00.xml']:
  f=p/fname
  s=f.read_text()
  for k,v in [('EnableDebug',1),('DebugModeFlag',1),('EventsLogMode',3),('DebugSysEventsMask',0)]:
   s=re.sub('(<'+k+'[^>]*>).*?(</'+k+'>)',lambda a:a[1]+str(v)+a[2],s)
  f.write_text(s)
 sec=2 if '_' in key else 30
 cmd=[str(rt/'NeuroModelerConsole.exe'),'--config',str(p/'project.ini'),'--start-calc','--calc-time',str(sec),'--exit-after-calc','--save-project']
 with (p/'console.log').open('wb') as log:
  t=time.perf_counter()
  z=subprocess.run(cmd,cwd=rt,stdout=log,stderr=subprocess.STDOUT,timeout=1200)
 (p/'trace.json').write_text(json.dumps(dict(command=cmd,wall=time.perf_counter()-t,exit=z.returncode,exe=hashlib.sha256((rt/'NeuroModelerConsole.exe').read_bytes()).hexdigest())))
 print(key,z.returncode,flush=True)

