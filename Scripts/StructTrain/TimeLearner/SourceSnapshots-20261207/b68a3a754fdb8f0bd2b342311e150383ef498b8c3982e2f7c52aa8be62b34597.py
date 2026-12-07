from pathlib import Path
import json,os
T=Path(os.environ['TEMP']);x=json.loads((T/'tl-cleanup-local-sizes-20261206.json').read_bytes())
print(json.dumps([(Path(r['path']).name,round(r['bytes']/1024**3,3),Path(r['path']).exists())for r in x['roots']],ensure_ascii=False))
