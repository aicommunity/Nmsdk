from pathlib import Path
import json,sys,matplotlib
sys.dont_write_bytecode=True
root=Path(r'E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
out=Path(r'E:/Science-Repo/TimeLearner-Documents/2026-11-26-cap24-short-cadence-pair-fc14');assert not(out/'scientific-figures').exists();result=render(out/'scientific-figure-sources.json',out/'scientific-figures');receipt=dict(figures=len(result['figures']),PNG=32,observations=16,visually_reviewed=False,new_native_calculation=False,matplotlib_version=matplotlib.__version__,Python=sys.executable,primary_restore_previously_verified=True);(out/'render-result.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
