import os,subprocess
from pathlib import Path
T=Path(os.environ['TEMP']);s=(T/'tl-build-old-growth-regression-20261204.py').read_text('utf-8-sig');s=s.replace("job='M40-legacy-growth-routing-old-SDK-build-20261204-r1'","job='M40-legacy-growth-routing-old-SDK-build-20261204-r2'")
p=T/'tl-build-old-growth-regression-r2-20261204.py';p.write_text(s,'utf8');subprocess.run([__import__('sys').executable,'-X','utf8','-I','-B',str(p)],check=True)

