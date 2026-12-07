import subprocess,sys,json
code="""import os,json
from pathlib import Path
p=Path(os.environ.get('NMSDK_STRUCTTRAIN_ARCHIVE_ROOT','//10.245.1.12/Nmsdk-StructTrainExpArchive'))
f=p/'experiments/2026-11-24/large-Branch-DATA3-eight-and-N0-SDK-de20.json'
s=json.loads(f.read_bytes())
print(json.dumps(dict(archive_root=str(p),catalog=str(f),catalog_bytes=f.stat().st_size,top_keys=list(s),catalog_record=s)))
"""
try:
    r=subprocess.run([sys.executable,'-B','-c',code],capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
    print(json.dumps(dict(read_only=True,returncode=r.returncode,observation=json.loads(r.stdout)if r.returncode==0 else None,error=r.stderr.decode('utf-8',errors='replace')[-1600:],no_native_model_started=True)))
except subprocess.TimeoutExpired:
    print(json.dumps(dict(read_only=True,execution='timeout',owned_metadata_child_closed=True,no_native_model_started=True)))
