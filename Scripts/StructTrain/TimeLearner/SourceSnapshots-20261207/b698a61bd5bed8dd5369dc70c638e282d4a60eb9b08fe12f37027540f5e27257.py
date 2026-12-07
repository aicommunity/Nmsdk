from pathlib import Path
import sys,json
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R));from Scripts.StructTrain.TimeLearner.property_drift import catalog
p=catalog(Path('E:/Science-Repo/pulselib-physical-before-history'),'aff4a110f98ed760cedb5aa772f797137981eb60');print(list(p));rows=p['records'];print(json.dumps(next(r for r in rows if r['name']=='ControllerVersion'),indent=2)[:4500])
