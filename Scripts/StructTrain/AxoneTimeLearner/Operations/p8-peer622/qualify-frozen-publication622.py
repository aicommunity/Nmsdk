import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
own=Path(r'C:\Projects\nmsdk-axone-control\p8-peer622-source-01')
sys.path.insert(0,str(own))
spec=importlib.util.spec_from_file_location('frozen_pub_support622',own/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
policy=support.read(own/'protocol.json')
ctx=support.PeerControl(622,Path(__file__),policy,source_files=11)
if __name__=='__main__':
    if sys.argv[1:]==['--worker']:
        import p8_frozen_publication_qualification as qualification
        raise SystemExit(qualification.run(ctx,support))
    raise SystemExit(ctx.run())