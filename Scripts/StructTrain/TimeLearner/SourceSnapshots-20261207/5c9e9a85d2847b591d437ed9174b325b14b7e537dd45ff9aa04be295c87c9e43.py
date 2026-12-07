from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
A=Path('/home/user/Nmsdk-experiments/operators/generated-catalogue-capture-20261130');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.external_archive import resolve
arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');p=arc/'experiments/2026-11-30/Gen-Ns-upper-count-four-probes-two-refusals-primary-20261130.json';q=json.loads(p.read_bytes());m=json.loads(resolve(q['bundle'],arc).read_bytes())['members'];print(json.dumps(dict(catalogue=q,member_count=len(m),roots=sorted(set(k.split('/')[0]for k in m)),example_results=[k for k in m if k.endswith('result.json')or k.endswith('job.json')][:25])))
'''
print(json.dumps(remote('Ns-upper-archive-layout4','4',s))[:6500])
