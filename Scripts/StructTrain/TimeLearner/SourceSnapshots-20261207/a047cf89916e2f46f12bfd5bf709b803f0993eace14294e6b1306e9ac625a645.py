from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/('COn-full-primary-audit-'+p['ip']+'-20261130');S=B/'readbacks'/p['source']/'train/native';a=json.loads((O/'full-primary-audit.json').read_bytes());t=a['training_audit'];pkg=json.loads((S/'train_stopped_state.json').read_bytes());print(json.dumps(dict(source_audit=t['source_audit'],package_keys=list(pkg),configuration=pkg['configuration'],capacitance_keys={k:(list(v) if type(v)is dict else len(v) if type(v)is list else v)for k,v in pkg.items()if'capacitance'in k},files=[dict(name=x.name,size=x.stat().st_size)for x in S.iterdir()if x.is_file()])))
'''
for ip,b,source in [('12','/home/user/Nmsdk-experiments','classic-nsgen-con-jump12-20261130-r2'),('17','/media/user/Data/TimeLearnerRefactor','branch-nsgen-con-m40-20261130-r2')]:
 r=remote('COn-source-and-projection-read-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,ip=ip,source=source))));print(ip,json.dumps(r)[:1900])
