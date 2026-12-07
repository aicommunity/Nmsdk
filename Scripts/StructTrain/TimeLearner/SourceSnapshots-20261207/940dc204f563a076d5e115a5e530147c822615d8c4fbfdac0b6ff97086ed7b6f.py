import os,subprocess,sys
from pathlib import Path
T=Path(os.environ['TEMP']);s=(T/'tl-run-old-growth-reproduction-20261204.py').read_text('utf-8-sig').replace('tl-legacy-growth-build-check-20261204.json','tl-legacy-growth-build-check-r2-20261204.json').replace('M40-legacy-growth-routing-old-SDK-build-20261204-r1-controls','M40-legacy-growth-routing-old-SDK-build-20261204-r2-controls').replace("job='M40-legacy-growth-routing-original-reproduction-20261204-r1'","job='M40-legacy-growth-routing-original-reproduction-20261204-r2'")
p=T/'tl-run-old-growth-reproduction-r2-20261204.py';p.write_text(s,'utf8');subprocess.run([sys.executable,'-X','utf8','-I','-B',str(p)],check=True)
