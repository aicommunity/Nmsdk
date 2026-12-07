from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor/readbacks');r=[]
for t,root in [('classic',B/'Gen-Ns-fixed-rejected-geometry-upper-counts-M40-20261130-r2'),('branch',B/'Gen-Ns-fixed-Branch-geometry-upper-counts-M40-20261130')]:
 for ns in [16,32]:
  N=root/(t+'-Ns'+str(ns))/'native';packet=json.loads((N/'probe_trial_1.json').read_bytes())['observation'];e=json.loads((N/'execution.json').read_bytes());r.append(dict(topology=t,Ns=ns,execution=e['execution'],observation_valid=packet['valid'],reasons=packet['reasons'],burst_assignments=packet['burst_assignments'],sample_count=packet['sample_count']))
print(json.dumps(r))
'''
print(remote('M40-upper-counts-original-peak-assignment','17',s))
