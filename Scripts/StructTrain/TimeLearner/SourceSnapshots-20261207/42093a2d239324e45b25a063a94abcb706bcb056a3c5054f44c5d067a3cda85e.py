from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
B=Path('/home/user/timelearner-refactor');A=B/'operators/fleet-workspace-466-20261130';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.frozen_physical_iti_study import declare_job
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4/candidate-Classic-Rs-frozen-test');original=json.loads((D/'native/job.json').read_bytes());job,design=declare_job(original,'rs-candidate-short-continuous-target-last-elder11-20261130',rotation=1,cadence='short',reset_policy='preserve_neuron_dynamics');print(json.dumps(dict(design=design,trial_count=len(job['trials']),duration=sum(t['duration']for t in job['trials']),runtime='/home/user/timelearner-refactor/readbacks/Elder-portable-Pulse0d-SDK-prepare-20261130/Console-runtime.json')))
'''
print(json.dumps(remote('Elder-Rs-cadence-native-admission','11',s))[:4500])
