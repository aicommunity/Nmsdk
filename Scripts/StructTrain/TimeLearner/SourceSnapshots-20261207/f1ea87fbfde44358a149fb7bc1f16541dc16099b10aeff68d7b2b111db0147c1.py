from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');C=B/'requests/stockgen-ns-classic-geometry2-m40-20261130';q=json.loads((C/'request.json').read_bytes());print(json.dumps(dict(request=q,git_paths=__import__('subprocess').check_output(['git','-C',str(C),'ls-files'],text=True),hostname=__import__('socket').gethostname())))
'''
print(json.dumps(remote('geometry2-template','17',s))[:8000])
