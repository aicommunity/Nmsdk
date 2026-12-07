from pathlib import Path
import os,ast
p=Path(os.environ['TEMP']).resolve()/'tl-advance-core12-galleries-20261203.py';s=p.read_text('utf-8-sig');needle="priority=[f'{t}-{n}-{v}'"
if "'--record-only'" not in s:
 i=s.index(needle);s=s[:i]+"if '--record-only' in sys.argv:\n p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\\n','utf8');print(json.dumps({'rendered':sum(r['state']=='rendered_awaiting_cache_publication'for r in d['cases'])}));raise SystemExit(0)\n"+s[i:]
 ast.parse(s);p.write_text(s,'utf8')
