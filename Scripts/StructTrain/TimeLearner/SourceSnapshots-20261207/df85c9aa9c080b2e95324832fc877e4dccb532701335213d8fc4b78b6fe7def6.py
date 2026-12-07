from pathlib import Path
import ast
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
for n in ['Scripts/StructTrain/TimeLearner/physical_model_data_evidence.py','Scripts/StructTrain/TimeLearner/prepared_physical_export.py','Scripts/StructTrain/TimeLearner/tests/test_physical_snapshot_native.py']:
 p=R/n;ast.parse(p.read_text('utf8'),filename=str(p),feature_version=(3,10));print('syntax OK',n)
