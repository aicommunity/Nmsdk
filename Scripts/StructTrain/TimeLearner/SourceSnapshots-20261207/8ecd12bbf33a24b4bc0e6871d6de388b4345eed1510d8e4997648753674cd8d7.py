import os,subprocess,sys
from pathlib import Path
T=Path(os.environ['TEMP']);s=(T/'tl-check-corrected-growth-routing-20261204.py').read_text('utf-8-sig').replace('M40-legacy-growth-routing-corrected-acceptance-20261204-r1','M40-legacy-growth-routing-corrected-acceptance-20261204-r2').replace('tl-corrected-growth-routing-actual-state-20261204.json','tl-corrected-growth-routing-actual-state-r2-20261204.json')
p=T/'tl-check-corrected-growth-routing-r2-20261204.py';p.write_text(s,'utf8');subprocess.run([sys.executable,'-X','utf8','-I','-B',str(p)],check=True)
