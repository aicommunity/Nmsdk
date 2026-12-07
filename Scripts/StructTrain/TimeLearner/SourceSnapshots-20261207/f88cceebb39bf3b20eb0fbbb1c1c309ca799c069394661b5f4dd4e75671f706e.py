from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/timelearner-refactor/readbacks/Rs-candidate-short-matched-reset-analysis-elder11-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','report.json']if(O/n).is_file()}))
'''
v=remote('Rs-matched-reset-candidate-analysis-final11','11',s);print(json.dumps({k:x for k,x in v.items()if k!='report.json'})[:1400])
