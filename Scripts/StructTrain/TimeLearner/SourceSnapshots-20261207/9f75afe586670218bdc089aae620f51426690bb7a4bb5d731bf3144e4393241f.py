from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
p=PAYLOAD;B=Path(p['base']);job=p['job'];pid=int(subprocess.check_output(['systemctl','--user','show','timelearner-'+job+'.service','--value','-p','MainPID'],text=True));P=Path('/proc')/str(pid);O=B/'readbacks'/job;r=dict(output_exists=O.exists(),output_files=[x.name for x in O.iterdir()]if O.exists()else [],io=(P/'io').read_text()if pid else None,py_spy=subprocess.run(['sh','-lc','command -v py-spy || true'],capture_output=True,text=True).stdout.strip());print(json.dumps(r))
'''
for ip,b,j in [('12','/home/user/Nmsdk-experiments','rs-fourth-reset-candidate12-20261130'),('17','/media/user/Data/TimeLearnerRefactor','rs-fourth-reset-baseline17-20261130')]:
 print(ip,remote('Rs-fourth-reset-resource-progress-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))))
