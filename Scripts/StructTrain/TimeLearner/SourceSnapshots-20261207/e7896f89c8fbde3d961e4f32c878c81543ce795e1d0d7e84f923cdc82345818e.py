from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import hashlib,json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');S=B/'source-Linux-window2-build-agent-20261129';R=B/'runtime-Linux-window2-build-agent-20261129';build=B/'build-Linux-window2-build-agent-20261129';F=S/'Tests/Integration/Libraries/Test_PulseLib_AdditionalStorageProfiles.cpp';out=dict(root=subprocess.check_output(['git','-C',str(S),'rev-parse','HEAD'],text=True).strip(),fixture_exists=F.is_file(),fixture_sha256=hashlib.sha256(F.read_bytes()).hexdigest()if F.is_file()else None,runtime_tests=[p.name for p in R.iterdir()if p.is_file()and p.name.startswith('Test_')],target_dirs=[p.name for p in(build/'Tests/Integration/Libraries/CMakeFiles').glob('*Pulse*')]);print(json.dumps(out))
'''
print(json.dumps(remote('M40-profile-fixture-existing-source-and-test-targets','17',s))[:3000])
