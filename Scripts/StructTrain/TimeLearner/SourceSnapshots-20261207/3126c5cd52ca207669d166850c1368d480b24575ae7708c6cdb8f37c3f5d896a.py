from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,shutil,subprocess
B=Path('/home/user/timelearner-refactor');j='Elder-additional-storage-eight-fresh-native-preflights-20261130';O=B/'readbacks'/j;print(json.dumps(dict(free_gib=shutil.disk_usage(B).free/1024**3,output_exists=O.exists(),journal=subprocess.check_output(['journalctl','--user','-u','timelearner-'+j+'.service','-n','6','--no-pager','-o','cat'],text=True)[-1600:])))
'''
print(json.dumps(remote('Elder-eight-profile-preflight-first-admission-diagnosis','11',s))[:2200])
