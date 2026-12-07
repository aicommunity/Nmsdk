from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/mnt/disk4tb/TimeLearnerRefactor');N=B/'readbacks/Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130/classic-Ns1/native';d=json.loads((N/'initial-state.json').read_bytes())['identity']['model'];print(json.dumps(dict(cache_first=d['caches'][0],binding_first=d['bindings'][0],symlinks=[str(p)for root in ['Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130','Gen-Ns-fixed-Branch-geometry-burst-mechanism-M40-20261130-r2']for p in(B/'readbacks'/root).rglob('*')if p.is_symlink()])))
'''
print(remote('Ns-analysis-source-shape','4',s))
