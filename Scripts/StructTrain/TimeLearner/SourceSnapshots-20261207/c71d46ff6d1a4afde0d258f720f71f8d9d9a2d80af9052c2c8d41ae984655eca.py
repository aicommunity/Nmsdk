from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,shlex
B=Path('/media/user/Data/TimeLearnerRefactor');build=B/'build-Linux-window2-build-agent-20261129';target=build/'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir';flags=(target/'flags.make').read_text();cmd=shlex.split((target/'link.txt').read_text());objects=[x for x in cmd if x.endswith('.o')];S=B/'source-Linux-window2-build-agent-20261129';out=dict(target=str(target),flags=flags,compiler=cmd[0],link_flags_and_libraries=[x for x in cmd if not x.endswith('.o')],support_objects=[x for x in objects if any(name in x for name in ['ConsoleLikeInit','ProbeAlgorithmMain','Libraries.cpp'])],object_count=len(objects),test_binary_bytes=(B/'runtime-Linux-window2-build-agent-20261129/Test_PulseLib_StorageComponents').stat().st_size,support_header_exists=(S/'Tests/Integration/Support/ConsoleLikeInit.h').exists());print(json.dumps(out))
'''
print(json.dumps(remote('M40-profile-fixture-isolated-object-link-plan','17',s))[:5500])
