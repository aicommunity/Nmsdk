from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
A=Path('/home/user/Nmsdk-experiments/operators/capacitance-admission-ad97-r2-20261130');O=Path('/home/user/Nmsdk-experiments/readbacks/Ctrim-declaration-tests-Jump12-20261130');assert not O.exists();O.mkdir()
with(O/'stdout.txt').open('xb')as out,(O/'stderr.txt').open('xb')as err:r=subprocess.run(['/usr/bin/python3','-B','-m','unittest','-v','Scripts.StructTrain.TimeLearner.tests.test_capacitance_training'],cwd=A,stdout=out,stderr=err,timeout=180)
p=dict(returncode=r.returncode,stderr=(O/'stderr.txt').read_text()[-6000:]);(O/'result.json').write_text(json.dumps(p,indent=2));print(json.dumps(p))
'''
print(remote('Ctrim-declaration-tests-Jump12','12',s,timeout=195))
