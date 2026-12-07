from pathlib import Path
import os
T=Path(os.environ['TEMP']);p=T/'tl-Ctrim-scoped-source-r3-20261130.py';s=p.read_text('utf-8-sig');s=s.replace("p=PAYLOAD;A=Path(BASE)/p['actor']", "p=PAYLOAD;A=Path(p['base'])/p['actor']");s=s.replace("script.replace('PAYLOAD',repr(p)).replace('BASE',repr(b))", "script.replace('PAYLOAD',repr(dict(p,base=b)))");p.write_text(s,'utf8')
