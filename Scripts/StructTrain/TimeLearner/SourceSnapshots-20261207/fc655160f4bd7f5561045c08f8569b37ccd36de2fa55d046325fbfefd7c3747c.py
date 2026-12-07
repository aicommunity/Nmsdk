from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');j='ClassicRs-short-matched-reset-Soma-LT-report-archive-reader4-20261130';O=B/'readbacks'/j;print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}))
'''
print(json.dumps(remote('Rs-short-32-report-archive-reader-final','4',s))[:4500])
