from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);q=json.loads(request.read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.linux_prebuilt_gate_cohort import main
main([str(request),*sys.argv[2:]])
