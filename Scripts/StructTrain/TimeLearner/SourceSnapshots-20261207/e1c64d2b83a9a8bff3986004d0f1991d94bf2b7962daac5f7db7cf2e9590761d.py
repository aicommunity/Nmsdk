from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json
B=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Core12-Classic-Ns-Gen-SomaLT-20261203');c=json.loads((B/'cache.json').read_bytes());m=json.loads((B/'soma/manifest.json').read_bytes());print(json.dumps({'cache_keys':list(c),'files_type':type(c.get('files')).__name__,'file_sample':list(c.get('files',{}))[:6],'figure_keys':list(m['figures'][0]),'first_figure':m['figures'][0]}))
'''
r=remote('core12-gen4-selected-QA-manifest-shape','17',s,timeout=45);(T/'tl-core12-gen4-selected-QA-manifest-shape.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r)[:5000])
