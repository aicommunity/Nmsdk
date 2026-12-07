import subprocess,json
s='''from pathlib import Path
import json,shutil
O=Path('/media/user/Data/TimeLearnerRefactor/readbacks/document-support-local-consolidation-20261206-a1');P=O/'received-support.tar.xz'
print(json.dumps(dict(received_bytes=P.stat().st_size if P.exists()else None,receipt_exists=(O/'receipt.json').is_file(),free_bytes=shutil.disk_usage(O).free)))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=40)
print(p.returncode,p.stdout,p.stderr[-800:])
