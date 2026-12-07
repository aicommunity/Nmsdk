import json,os
from pathlib import Path
p=Path(os.environ['TEMP'])/'timelearner-Win8-full-primary-template-controls-20261130.json';s=json.loads(p.read_bytes())['prepare.py'];print('\n'.join(x for x in s.splitlines()if any(k in x for k in ['.Path','.Arguments','python','Start-Process','WindowStyle'])))
