from pathlib import Path
import subprocess,sys,time,os,json
T=Path(os.environ['TEMP']).resolve();helper=T/'tl-advance-fast3-galleries-20261203.py';declaration=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner/RetainedFast3GalleryDeclaration-20261203.json')
for attempt in range(90):
 p=subprocess.run([sys.executable,'-X','utf8','-I','-B',str(helper)],capture_output=True,text=True,encoding='utf8',timeout=90)
 print(p.stdout.strip(),flush=True)
 if p.returncode:
  print(p.stderr[-3000:],flush=True);raise SystemExit(p.returncode)
 d=json.loads(declaration.read_bytes())
 if all(r.get('actual_readback',{}).get('terminal.json',{}).get('execution')=='completed'for r in d['cases']):
  print('All four retained Fast3 state galleries rendered.',flush=True);raise SystemExit(0)
 time.sleep(20)
raise SystemExit('Bounded gallery advancement finished with pending cases; do not restart an owned renderer.')
