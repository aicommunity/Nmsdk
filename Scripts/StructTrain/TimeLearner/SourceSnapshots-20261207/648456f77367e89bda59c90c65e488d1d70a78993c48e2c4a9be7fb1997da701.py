from pathlib import Path
import sys,json,importlib.util
sys.dont_write_bytecode=True;request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());A=Path(q['actor'])
if not A.exists():
 assert len(sys.argv)==2
 path=Path(q['bootstrap_actor'])/'Scripts/StructTrain/TimeLearner/git_source_restore.py';spec=importlib.util.spec_from_file_location('bootstrap_restore',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);r=m.restore_repository(A,json.loads((C/'projection.json').read_bytes()),C);assert r['commit']==q['actor_commit']
sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.linux_prebuilt_gate_cohort import main
main([str(request),*sys.argv[2:]])
