"""Known C20 and C26 training inputs only."""
from pathlib import Path
import json
for name in ['C20','C26']:
    j=json.loads(Path(name+'/D-S/D-S-train.json').read_bytes())
    assert j['train'] and not j['inputs'] and not j['model'] and len(j['calibration'])==16
    print(name)
    for row in [j['target'],*j['calibration']]:print(*row)
