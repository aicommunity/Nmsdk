import os,subprocess,sys
from pathlib import Path
T=Path(os.environ['TEMP']);s=(T/'tl-check-growth-build-20261204.py').read_text('utf-8-sig').replace('M40-legacy-growth-routing-old-SDK-build-20261204-r1','M40-legacy-growth-routing-old-SDK-build-20261204-r2').replace('tl-legacy-growth-build-check-20261204.json','tl-legacy-growth-build-check-r2-20261204.json')
p=T/'tl-check-growth-build-r2-20261204.py';p.write_text(s,'utf8');subprocess.run([sys.executable,'-X','utf8','-I','-B',str(p)],check=True)
