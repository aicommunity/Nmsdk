from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
base=Path('C:/Projects/TimeLearnerWorker')
sys.path.insert(0,str(base/'source-terminal-physical-data8-win-a4'))
from Scripts.StructTrain.TimeLearner.external_archive import _root
root=Path('//10.245.1.12/Nmsdk-StructTrainExpArchive')
try:
 checked=_root(root);marker=json.loads((checked/'archive.root.json').read_bytes())
 print(json.dumps(dict(available=True,root=str(checked),marker=marker,written=False)))
except (OSError,ValueError,RuntimeError) as e:
 print(json.dumps(dict(available=False,root=str(root),error_type=type(e).__name__,reason=str(e),written=False)))
