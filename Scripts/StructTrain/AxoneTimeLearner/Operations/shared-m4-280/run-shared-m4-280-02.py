"""Fresh source02 bootstrap; original checker and its failed output stay intact."""
import hashlib,json,runpy,socket,sys
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
own=Path(r'C:\Projects\nmsdk-axone-control\shared-m4-280-source-02');manifest=own/'source.json';assert manifest.stat().st_size<=1024**2
row=next(r for r in json.loads(manifest.read_bytes())['files']if Path(r['workspace_path']).name==Path(__file__).name)
raw=Path(__file__).read_bytes();assert len(raw)==row['bytes']and hashlib.sha256(raw).hexdigest()==row['sha256']
runpy.run_path(str(own/'qualify-shared-m4-280.py'),run_name='__main__')
