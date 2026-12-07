import os,subprocess,sys
from pathlib import Path
T=Path(os.environ['TEMP']);s=(T/'tl-check-original-ClassicRs-archive-20261204.py').read_text('utf-8-sig').replace('Jump12-matched-ClassicRs-legacy-complete-primary-20261204-r1','Jump12-matched-ClassicRs-legacy-complete-primary-20261204-r2').replace('tl-ClassicRs-primary-archive-actual-state-20261204.json','tl-ClassicRs-primary-archive-actual-state-r2-20261204.json');p=T/'tl-check-original-ClassicRs-archive-r2-20261204.py';p.write_text(s,'utf8');subprocess.run([sys.executable,'-X','utf8','-I','-B',str(p)],check=True)
