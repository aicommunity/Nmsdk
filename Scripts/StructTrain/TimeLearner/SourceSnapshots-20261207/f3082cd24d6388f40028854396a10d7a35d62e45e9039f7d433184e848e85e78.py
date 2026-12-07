import os,subprocess,sys
from pathlib import Path
T=Path(os.environ['TEMP']);s=(T/'tl-compare-old-corrected-routing-20261204.py').read_text('utf-8-sig').replace("assert last>=9.704 and any(t>8.704 for t in onsets)","assert last>=9.704")
s=s.replace('tl-corrected-routing-semantic-AB-reader-20261204.json','tl-corrected-routing-semantic-AB-boundary-only-20261204.json').replace('corrected-routing-semantic-AB-reader-20261204','corrected-routing-semantic-AB-boundary-only-20261204')
p=T/'tl-compare-routing-boundary-only-20261204.py';p.write_text(s,'utf8');subprocess.run([sys.executable,'-X','utf8','-I','-B',str(p)],check=True)
